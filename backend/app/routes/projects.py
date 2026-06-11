from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from bson import ObjectId

from app.database import db
from app.schemas.project import ProjectCreate, ProjectUpdate
from app.schemas.user import UserRole
from app.services.project_service import get_dependency_status, get_effective_project_status
from app.utils.dependencies import get_current_user, get_user_role, has_project_access, user_id_str
from app.utils.serializers import serialize_doc, to_object_id


router = APIRouter()


async def _validate_dependency_ids(depends_on: list[str], project_id: ObjectId | None = None) -> list[ObjectId]:
    deduped: list[str] = []
    seen: set[str] = set()
    for project_ref in depends_on:
        trimmed = project_ref.strip()
        if not trimmed:
            continue
        if trimmed in seen:
            continue
        seen.add(trimmed)
        deduped.append(trimmed)

    object_ids: list[ObjectId] = []
    for dependency_id in deduped:
        try:
            object_ids.append(to_object_id(dependency_id))
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=f"Invalid project dependency id: {dependency_id}") from exc

    if project_id and project_id in object_ids:
        raise HTTPException(status_code=400, detail="A project cannot depend on itself")

    return object_ids


async def _would_create_cycle(project_id: ObjectId, dependency_ids: list[ObjectId]) -> bool:
    if not dependency_ids:
        return False

    pending = list(dependency_ids)
    visited: set[ObjectId] = set()

    while pending:
        current = pending.pop()
        if current == project_id:
            return True
        if current in visited:
            continue
        visited.add(current)

        node = await db.projects.find_one({"_id": current}, {"depends_on": 1})
        if not node:
            continue
        for dep in node.get("depends_on", []):
            if dep not in visited:
                pending.append(dep)

    return False


async def _validate_employee_ids(employee_ids: list[str]) -> list[ObjectId]:
    if not employee_ids:
        return []

    deduped: list[str] = []
    seen: set[str] = set()
    for employee_id in employee_ids:
        trimmed = employee_id.strip()
        if not trimmed:
            continue
        if trimmed in seen:
            continue
        seen.add(trimmed)
        deduped.append(trimmed)

    object_ids: list[ObjectId] = []
    for employee_id in deduped:
        try:
            object_ids.append(to_object_id(employee_id))
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=f"Invalid employee id: {employee_id}") from exc

    users = await db.users.find({"_id": {"$in": object_ids}}).to_list(length=2000)
    user_map = {item["_id"]: item for item in users}
    missing = [str(oid) for oid in object_ids if oid not in user_map]
    if missing:
        raise HTTPException(status_code=400, detail=f"Unknown employee ids: {', '.join(missing)}")

    invalid_roles = [item.get("name", str(item["_id"])) for item in users if item.get("role") != UserRole.EMPLOYEE.value]
    if invalid_roles:
        raise HTTPException(status_code=400, detail=f"Only employees can be assigned: {', '.join(invalid_roles)}")

    return object_ids


async def _sync_project_assignments(project_id: ObjectId, employee_ids: list[ObjectId]) -> None:
    await db.assignments.delete_many({"project_id": project_id, "task_id": None})
    if not employee_ids:
        return

    payload = [
        {
            "user_id": employee_id,
            "project_id": project_id,
            "task_id": None,
            "role": "contributor",
        }
        for employee_id in employee_ids
    ]
    await db.assignments.insert_many(payload)


async def _upsert_project_budget(project_id: ObjectId, amount: float) -> None:
    existing = await db.budgets.find_one({"project_id": project_id})
    now = datetime.now(timezone.utc)

    if existing:
        await db.budgets.update_one(
            {"_id": existing["_id"]},
            {
                "$set": {
                    "amount": amount,
                    "updated_at": now,
                }
            },
        )
        return

    await db.budgets.insert_one(
        {
            "project_id": project_id,
            "amount": amount,
            "spent": 0,
            "category": "General",
            "created_at": now,
            "updated_at": now,
        }
    )


async def _project_ids_for_employee(employee_id: str) -> list[str]:
    assignments = await db.tasks.find({"assigned_to": to_object_id(employee_id)}).to_list(length=2000)
    return list({str(item["project_id"]) for item in assignments})


async def _enrich_project(project: dict) -> dict:
    serialized = serialize_doc(project)
    dependency_status = await get_dependency_status(db, project)
    budgets = await db.budgets.find({"project_id": project["_id"]}).to_list(length=500)
    project_tasks = await db.tasks.find({"project_id": project["_id"]}).to_list(length=2000)
    assignments = await db.assignments.find({"project_id": project["_id"]}).to_list(length=500)
    employee_ids = list({assignment["user_id"] for assignment in assignments})

    manager = None
    if project.get("assigned_manager_id"):
        manager = await db.users.find_one({"_id": project.get("assigned_manager_id")})

    employees = []
    if employee_ids:
        employees = await db.users.find({"_id": {"$in": employee_ids}}).to_list(length=500)

    budget_total = float(sum(item.get("amount", 0) for item in budgets))
    budget_spent = float(sum(item.get("spent", 0) for item in budgets))
    budget_spent_percentage = 0.0
    if budget_total > 0:
        budget_spent_percentage = round((budget_spent / budget_total) * 100, 2)

    blocked_tasks_count = 0
    for task in project_tasks:
        blocker = None
        if task.get("blocked_by_task_id"):
            blocker = await db.tasks.find_one({"_id": task.get("blocked_by_task_id")})
        if (blocker and blocker.get("status") != "completed") or task.get("status") == "blocked":
            blocked_tasks_count += 1

    serialized["depends_on"] = [str(dep) for dep in project.get("depends_on", [])]
    serialized["dependency_details"] = dependency_status["depends_on"]
    serialized["is_blocked"] = dependency_status["is_blocked"]
    serialized["blocking_dependencies"] = dependency_status["blocking_dependencies"]
    serialized["blocking_dependency_names"] = [
        item["name"] for item in dependency_status["depends_on"] if not item.get("is_completed")
    ]
    serialized["status"] = get_effective_project_status(project, dependency_status["is_blocked"])
    serialized["created_by"] = str(project.get("created_by")) if project.get("created_by") else ""
    serialized["assigned_manager_id"] = (
        str(project.get("assigned_manager_id")) if project.get("assigned_manager_id") else None
    )
    serialized["progress"] = int(project.get("progress", 0))
    serialized["budget_total"] = budget_total
    serialized["budget_spent"] = budget_spent
    serialized["budget_spent_percentage"] = budget_spent_percentage
    serialized["assigned_manager_name"] = manager.get("name") if manager else None
    serialized["assigned_employee_ids"] = [str(employee["_id"]) for employee in employees]
    serialized["assigned_employee_names"] = [employee.get("name", "") for employee in employees]
    serialized["blocked_tasks_count"] = blocked_tasks_count
    serialized["has_blocked_tasks"] = blocked_tasks_count > 0
    return serialized


@router.post("/")
async def create_project(payload: ProjectCreate, current_user: dict = Depends(get_current_user)) -> dict:
    role = get_user_role(current_user)
    if role not in {UserRole.ADMIN, UserRole.PROJECT_MANAGER}:
        raise HTTPException(status_code=403, detail="Insufficient permissions")

    dependency_ids = await _validate_dependency_ids(payload.depends_on)
    employee_ids = await _validate_employee_ids(payload.assigned_employee_ids)

    assigned_manager_id = None
    if role == UserRole.PROJECT_MANAGER:
        assigned_manager_id = current_user["_id"]
    elif payload.assigned_manager_id:
        try:
            assigned_manager_id = to_object_id(payload.assigned_manager_id)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Invalid assigned manager id") from exc
    else:
        assigned_manager_id = current_user["_id"]

    new_project = {
        "name": payload.name,
        "description": payload.description,
        "status": payload.status.value,
        "progress": payload.progress,
        "start_date": payload.start_date,
        "due_date": payload.due_date,
        "depends_on": dependency_ids,
        "created_by": current_user["_id"],
        "assigned_manager_id": assigned_manager_id,
        "created_at": datetime.now(timezone.utc),
    }

    result = await db.projects.insert_one(new_project)
    await _sync_project_assignments(result.inserted_id, employee_ids)
    if payload.budget_amount is not None:
        await _upsert_project_budget(result.inserted_id, payload.budget_amount)

    created = await db.projects.find_one({"_id": result.inserted_id})
    return await _enrich_project(created)


@router.get("/")
async def list_projects(current_user: dict = Depends(get_current_user)) -> list[dict]:
    role = get_user_role(current_user)
    query: dict = {}

    if role == UserRole.PROJECT_MANAGER:
        query = {
            "$or": [
                {"assigned_manager_id": current_user["_id"]},
                {"created_by": current_user["_id"]},
            ]
        }

    projects = await db.projects.find(query).sort("created_at", -1).to_list(length=1000)
    if role == UserRole.EMPLOYEE:
        assigned_ids = set(await _project_ids_for_employee(user_id_str(current_user)))
        projects = [project for project in projects if str(project["_id"]) in assigned_ids]

    enriched_projects = []
    for project in projects:
        enriched_projects.append(await _enrich_project(project))
    return enriched_projects


@router.get("/options")
async def list_project_options(current_user: dict = Depends(get_current_user)) -> list[dict]:
    projects = await list_projects(current_user)
    return [
        {
            "id": project["id"],
            "name": project["name"],
            "status": project["status"],
            "is_completed": project["status"] == "completed",
        }
        for project in projects
    ]


@router.get("/{id}")
async def get_project(id: str, current_user: dict = Depends(get_current_user)) -> dict:
    try:
        project = await db.projects.find_one({"_id": to_object_id(id)})
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid project id") from exc

    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    assigned_ids = None
    if get_user_role(current_user) == UserRole.EMPLOYEE:
        assigned_ids = await _project_ids_for_employee(user_id_str(current_user))

    if not has_project_access(current_user, project, assigned_ids):
        raise HTTPException(status_code=403, detail="Insufficient permissions")

    return await _enrich_project(project)


@router.put("/{id}")
async def update_project(id: str, payload: ProjectUpdate, current_user: dict = Depends(get_current_user)) -> dict:
    role = get_user_role(current_user)
    if role not in {UserRole.ADMIN, UserRole.PROJECT_MANAGER}:
        raise HTTPException(status_code=403, detail="Insufficient permissions")

    try:
        project_id = to_object_id(id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid project id") from exc

    project = await db.projects.find_one({"_id": project_id})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    if not has_project_access(current_user, project):
        raise HTTPException(status_code=403, detail="Insufficient permissions")

    update_data = payload.model_dump(exclude_unset=True)
    if "depends_on" in update_data and update_data["depends_on"] is not None:
        dependency_ids = await _validate_dependency_ids(update_data["depends_on"], project_id=project_id)
        if await _would_create_cycle(project_id, dependency_ids):
            raise HTTPException(status_code=400, detail="Circular dependency detected")
        update_data["depends_on"] = dependency_ids
    if "status" in update_data and update_data["status"] is not None:
        update_data["status"] = update_data["status"].value
    if "assigned_manager_id" in update_data and update_data["assigned_manager_id"]:
        try:
            update_data["assigned_manager_id"] = to_object_id(update_data["assigned_manager_id"])
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Invalid assigned manager id") from exc

    employee_ids: list[ObjectId] | None = None
    if "assigned_employee_ids" in update_data and update_data["assigned_employee_ids"] is not None:
        employee_ids = await _validate_employee_ids(update_data["assigned_employee_ids"])
    update_data.pop("assigned_employee_ids", None)

    budget_amount = update_data.pop("budget_amount", None)

    if update_data:
        await db.projects.update_one({"_id": project_id}, {"$set": update_data})
    if employee_ids is not None:
        await _sync_project_assignments(project_id, employee_ids)
    if budget_amount is not None:
        await _upsert_project_budget(project_id, budget_amount)

    updated = await db.projects.find_one({"_id": project_id})
    return await _enrich_project(updated)


@router.delete("/{id}")
async def delete_project(id: str, current_user: dict = Depends(get_current_user)) -> dict:
    role = get_user_role(current_user)
    if role not in {UserRole.ADMIN, UserRole.PROJECT_MANAGER}:
        raise HTTPException(status_code=403, detail="Insufficient permissions")

    try:
        project_id = to_object_id(id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid project id") from exc

    project = await db.projects.find_one({"_id": project_id})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    if role == UserRole.PROJECT_MANAGER and not has_project_access(current_user, project):
        raise HTTPException(status_code=403, detail="Insufficient permissions")

    await db.projects.delete_one({"_id": project_id})
    return {"message": "Project deleted"}


@router.get("/{id}/dependencies")
async def get_project_dependencies(id: str, current_user: dict = Depends(get_current_user)) -> dict:
    try:
        project = await db.projects.find_one({"_id": to_object_id(id)})
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid project id") from exc

    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    assigned_ids = None
    if get_user_role(current_user) == UserRole.EMPLOYEE:
        assigned_ids = await _project_ids_for_employee(user_id_str(current_user))
    if not has_project_access(current_user, project, assigned_ids):
        raise HTTPException(status_code=403, detail="Insufficient permissions")

    status = await get_dependency_status(db, project)
    return {
        "project_id": id,
        "dependencies": status["depends_on"],
    }


@router.get("/{id}/dependency-status")
async def get_project_dependency_status(id: str, current_user: dict = Depends(get_current_user)) -> dict:
    try:
        project = await db.projects.find_one({"_id": to_object_id(id)})
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid project id") from exc

    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    assigned_ids = None
    if get_user_role(current_user) == UserRole.EMPLOYEE:
        assigned_ids = await _project_ids_for_employee(user_id_str(current_user))
    if not has_project_access(current_user, project, assigned_ids):
        raise HTTPException(status_code=403, detail="Insufficient permissions")

    status = await get_dependency_status(db, project)
    serialized = serialize_doc(project)

    return {
        "project_id": serialized["id"],
        "project_status": get_effective_project_status(project, status["is_blocked"]),
        "is_blocked": status["is_blocked"],
        "blocking_dependencies": status["blocking_dependencies"],
        "dependencies": status["depends_on"],
        "blocking_dependency_names": [item["name"] for item in status["depends_on"] if not item.get("is_completed")],
        "warning": "Project is blocked by incomplete dependencies" if status["is_blocked"] else None,
    }


@router.get("/{id}/progress")
async def get_project_progress(id: str, current_user: dict = Depends(get_current_user)) -> dict:
    try:
        project = await db.projects.find_one({"_id": to_object_id(id)})
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid project id") from exc

    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    assigned_ids = None
    if get_user_role(current_user) == UserRole.EMPLOYEE:
        assigned_ids = await _project_ids_for_employee(user_id_str(current_user))
    if not has_project_access(current_user, project, assigned_ids):
        raise HTTPException(status_code=403, detail="Insufficient permissions")

    tasks = await db.tasks.find({"project_id": project["_id"]}).to_list(length=2000)
    completed_tasks = len([item for item in tasks if item.get("status") == "completed"])
    task_progress = round((completed_tasks / len(tasks)) * 100, 2) if tasks else 0

    return {
        "project_id": id,
        "manual_progress": int(project.get("progress", 0)),
        "task_progress": task_progress,
        "total_tasks": len(tasks),
        "completed_tasks": completed_tasks,
    }


@router.get("/{project_id}/blocked-tasks")
async def get_project_blocked_tasks(project_id: str, current_user: dict = Depends(get_current_user)) -> list[dict]:
    try:
        oid = to_object_id(project_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid project id") from exc

    project = await db.projects.find_one({"_id": oid})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    assigned_ids = None
    if get_user_role(current_user) == UserRole.EMPLOYEE:
        assigned_ids = await _project_ids_for_employee(user_id_str(current_user))
    if not has_project_access(current_user, project, assigned_ids):
        raise HTTPException(status_code=403, detail="Insufficient permissions")

    tasks = await db.tasks.find({"project_id": oid}).to_list(length=2000)
    blocked = []
    for task in tasks:
        blocker = None
        if task.get("blocked_by_task_id"):
            blocker = await db.tasks.find_one({"_id": task.get("blocked_by_task_id")})
        if (blocker and blocker.get("status") != "completed") or task.get("status") == "blocked":
            blocked.append(
                {
                    "id": str(task["_id"]),
                    "title": task.get("title"),
                    "blocked_by_task_id": str(task.get("blocked_by_task_id")) if task.get("blocked_by_task_id") else None,
                    "dependency_note": task.get("dependency_note"),
                }
            )
    return blocked
