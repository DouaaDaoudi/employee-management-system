from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException

from app.database import db
from app.schemas.task import TaskCreate, TaskStatus, TaskUpdate
from app.schemas.user import UserRole
from app.utils.dependencies import get_current_user, get_user_role, has_project_access, user_id_str
from app.utils.serializers import serialize_doc, to_object_id


router = APIRouter()


def _is_completed_status(status: str) -> bool:
    return status == TaskStatus.COMPLETED.value


async def _blocking_task(task: dict) -> dict | None:
    blocker_id = task.get("blocked_by_task_id")
    if not blocker_id:
        return None
    return await db.tasks.find_one({"_id": blocker_id})


def _is_task_due_overdue(task: dict) -> bool:
    due_date = task.get("due_date")
    if not due_date:
        return False
    now = datetime.now(timezone.utc)
    if due_date.tzinfo is None:
        due_date = due_date.replace(tzinfo=timezone.utc)
    return due_date < now


async def _is_task_blocked(task: dict) -> bool:
    blocker = await _blocking_task(task)
    if blocker and not _is_completed_status(blocker.get("status", TaskStatus.TODO.value)):
        return True
    return task.get("status") == TaskStatus.BLOCKED.value


async def _effective_task_status(task: dict) -> str:
    status = task.get("status", TaskStatus.TODO.value)
    if await _is_task_blocked(task):
        return TaskStatus.BLOCKED.value

    if _is_completed_status(status):
        return status

    if _is_task_due_overdue(task):
        return TaskStatus.OVERDUE.value

    return status


async def _serialize_task(task: dict) -> dict:
    serialized = serialize_doc(task)
    serialized["project_id"] = str(task["project_id"])
    serialized["assigned_to"] = str(task["assigned_to"]) if task.get("assigned_to") else None
    serialized["blocked_by_task_id"] = str(task["blocked_by_task_id"]) if task.get("blocked_by_task_id") else None
    serialized["blocked_by_project_id"] = str(task["blocked_by_project_id"]) if task.get("blocked_by_project_id") else None
    serialized["blocked_by_project_name"] = None
    serialized["status"] = await _effective_task_status(task)
    serialized["priority"] = task.get("priority", "medium")

    project = await db.projects.find_one({"_id": task["project_id"]})
    serialized["project_name"] = project.get("name") if project else "Unknown project"

    if task.get("assigned_to"):
        user = await db.users.find_one({"_id": task["assigned_to"]})
        serialized["assigned_to_name"] = user.get("name") if user else None
    else:
        serialized["assigned_to_name"] = None

    if task.get("blocked_by_task_id"):
        blocker = await db.tasks.find_one({"_id": task["blocked_by_task_id"]})
        if blocker:
            serialized["blocked_by_task_title"] = blocker.get("title")
        else:
            serialized["blocked_by_task_title"] = None
    else:
        serialized["blocked_by_task_title"] = None

    if task.get("blocked_by_project_id"):
        blocked_project = await db.projects.find_one({"_id": task["blocked_by_project_id"]})
        serialized["blocked_by_project_name"] = blocked_project.get("name") if blocked_project else None

    return serialized


async def _employee_project_ids(user_id: str) -> list[str]:
    tasks = await db.tasks.find({"assigned_to": to_object_id(user_id)}).to_list(length=2000)
    return list({str(task["project_id"]) for task in tasks})


async def _role_scoped_tasks(current_user: dict) -> list[dict]:
    role = get_user_role(current_user)

    if role == UserRole.ADMIN:
        return await db.tasks.find({}).to_list(length=3000)

    if role == UserRole.EMPLOYEE:
        return await db.tasks.find({"assigned_to": current_user["_id"]}).to_list(length=3000)

    projects = await db.projects.find(
        {
            "$or": [
                {"assigned_manager_id": current_user["_id"]},
                {"created_by": current_user["_id"]},
            ]
        }
    ).to_list(length=1000)
    allowed_project_ids = [project["_id"] for project in projects]
    return await db.tasks.find({"project_id": {"$in": allowed_project_ids}}).to_list(length=3000)


@router.post("/")
async def create_task(payload: TaskCreate, current_user: dict = Depends(get_current_user)) -> dict:
    role = get_user_role(current_user)
    if role not in {UserRole.ADMIN, UserRole.PROJECT_MANAGER}:
        raise HTTPException(status_code=403, detail="Insufficient permissions")

    try:
        project_id = to_object_id(payload.project_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid project id") from exc

    project = await db.projects.find_one({"_id": project_id})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    if role == UserRole.PROJECT_MANAGER and not has_project_access(current_user, project):
        raise HTTPException(status_code=403, detail="Insufficient permissions")

    assigned_to = None
    if payload.assigned_to:
        try:
            assigned_to = to_object_id(payload.assigned_to)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Invalid assignee id") from exc

        assigned_user = await db.users.find_one({"_id": assigned_to})
        if not assigned_user or assigned_user.get("role") != UserRole.EMPLOYEE.value:
            raise HTTPException(status_code=400, detail="Tasks can only be assigned to employees")

    blocked_by_task_id = None
    blocked_by_project_id = None
    if payload.blocked_by_task_id:
        try:
            blocked_by_task_id = to_object_id(payload.blocked_by_task_id)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Invalid blocked by task id") from exc

        blocker = await db.tasks.find_one({"_id": blocked_by_task_id})
        if not blocker:
            raise HTTPException(status_code=404, detail="Blocking task not found")
        blocked_by_project_id = blocker.get("project_id")

    if payload.blocked_by_project_id and not blocked_by_project_id:
        try:
            blocked_by_project_id = to_object_id(payload.blocked_by_project_id)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Invalid blocked by project id") from exc

    task = {
        "project_id": project_id,
        "title": payload.title,
        "description": payload.description,
        "status": payload.status.value,
        "priority": payload.priority.value,
        "assigned_to": assigned_to,
        "due_date": payload.due_date,
        "blocked_by_task_id": blocked_by_task_id,
        "blocked_by_project_id": blocked_by_project_id,
        "dependency_note": payload.dependency_note,
        "created_at": datetime.now(timezone.utc),
        "updated_at": datetime.now(timezone.utc),
    }
    result = await db.tasks.insert_one(task)
    created = await db.tasks.find_one({"_id": result.inserted_id})
    return await _serialize_task(created)


@router.get("/")
async def list_tasks(current_user: dict = Depends(get_current_user)) -> list[dict]:
    tasks = await _role_scoped_tasks(current_user)
    return [await _serialize_task(task) for task in tasks]


@router.get("/blocked")
async def list_blocked_tasks(current_user: dict = Depends(get_current_user)) -> list[dict]:
    tasks = await _role_scoped_tasks(current_user)
    output = []
    for task in tasks:
        if await _is_task_blocked(task):
            output.append(await _serialize_task(task))
    return output


@router.get("/project/{project_id}")
async def list_tasks_by_project(project_id: str, current_user: dict = Depends(get_current_user)) -> list[dict]:
    try:
        oid = to_object_id(project_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid project id") from exc

    project = await db.projects.find_one({"_id": oid})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    assigned_ids = None
    if get_user_role(current_user) == UserRole.EMPLOYEE:
        assigned_ids = await _employee_project_ids(user_id_str(current_user))
    if not has_project_access(current_user, project, assigned_ids):
        raise HTTPException(status_code=403, detail="Insufficient permissions")

    tasks = await db.tasks.find({"project_id": oid}).to_list(length=3000)
    return [await _serialize_task(task) for task in tasks]


@router.get("/{id}/dependency-status")
async def get_task_dependency_status(id: str, current_user: dict = Depends(get_current_user)) -> dict:
    try:
        task_id = to_object_id(id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid task id") from exc

    task = await db.tasks.find_one({"_id": task_id})
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    project = await db.projects.find_one({"_id": task["project_id"]})
    assigned_ids = None
    if get_user_role(current_user) == UserRole.EMPLOYEE:
        assigned_ids = await _employee_project_ids(user_id_str(current_user))
    if not project or not has_project_access(current_user, project, assigned_ids):
        raise HTTPException(status_code=403, detail="Insufficient permissions")

    blocker = await _blocking_task(task)
    blocked_project = None
    if task.get("blocked_by_project_id"):
        blocked_project = await db.projects.find_one({"_id": task.get("blocked_by_project_id")})

    task_project = await db.projects.find_one({"_id": task.get("project_id")})

    is_blocked = await _is_task_blocked(task)
    if blocker and blocked_project and is_blocked:
        message = (
            f"{task.get('title')} is waiting on {blocker.get('title')} "
            f"from {blocked_project.get('name', 'Unknown project')}."
        )
    elif blocker and blocked_project and not is_blocked:
        message = "Dependency cleared - this task is ready."
    elif blocker and is_blocked:
        message = f"{task.get('title')} is waiting on {blocker.get('title')}."
    else:
        message = "Dependency cleared - this task is ready."

    if task.get("dependency_note") and is_blocked:
        message = f"{message} {task.get('dependency_note')}"

    return {
        "task_name": task.get("title"),
        "task_project_name": task_project.get("name") if task_project else "Unknown project",
        "blocked_by_task_name": blocker.get("title") if blocker else None,
        "blocked_by_project_name": blocked_project.get("name") if blocked_project else None,
        "blocker_status": blocker.get("status") if blocker else None,
        "current_task": await _serialize_task(task),
        "blocked_by_task": await _serialize_task(blocker) if blocker else None,
        "blocked_by_project": serialize_doc(blocked_project) if blocked_project else None,
        "is_blocked": is_blocked,
        "message": message,
    }


@router.put("/{id}")
async def update_task(id: str, payload: TaskUpdate, current_user: dict = Depends(get_current_user)) -> dict:
    try:
        task_id = to_object_id(id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid task id") from exc

    task = await db.tasks.find_one({"_id": task_id})
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    role = get_user_role(current_user)
    update_data = payload.model_dump(exclude_unset=True)

    if role == UserRole.EMPLOYEE:
        if task.get("assigned_to") != current_user["_id"]:
            raise HTTPException(status_code=403, detail="Employees can only update assigned tasks")
        if set(update_data.keys()) - {"status"}:
            raise HTTPException(status_code=403, detail="Employees can only update task status")

    if role == UserRole.PROJECT_MANAGER:
        project = await db.projects.find_one({"_id": task["project_id"]})
        if not project or not has_project_access(current_user, project):
            raise HTTPException(status_code=403, detail="Insufficient permissions")

    if "status" in update_data and update_data["status"] is not None:
        update_data["status"] = update_data["status"].value
    if "priority" in update_data and update_data["priority"] is not None:
        update_data["priority"] = update_data["priority"].value
    if "assigned_to" in update_data and update_data["assigned_to"] is not None:
        try:
            update_data["assigned_to"] = to_object_id(update_data["assigned_to"])
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Invalid assignee id") from exc

    if "blocked_by_task_id" in update_data and update_data["blocked_by_task_id"]:
        try:
            update_data["blocked_by_task_id"] = to_object_id(update_data["blocked_by_task_id"])
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Invalid blocked by task id") from exc

        blocker = await db.tasks.find_one({"_id": update_data["blocked_by_task_id"]})
        if not blocker:
            raise HTTPException(status_code=404, detail="Blocking task not found")
        update_data["blocked_by_project_id"] = blocker.get("project_id")

    if "blocked_by_project_id" in update_data and update_data["blocked_by_project_id"]:
        try:
            update_data["blocked_by_project_id"] = to_object_id(update_data["blocked_by_project_id"])
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Invalid blocked by project id") from exc

    update_data["updated_at"] = datetime.now(timezone.utc)
    await db.tasks.update_one({"_id": task_id}, {"$set": update_data})
    updated = await db.tasks.find_one({"_id": task_id})
    return await _serialize_task(updated)


@router.delete("/{id}")
async def delete_task(id: str, current_user: dict = Depends(get_current_user)) -> dict:
    role = get_user_role(current_user)
    if role not in {UserRole.ADMIN, UserRole.PROJECT_MANAGER}:
        raise HTTPException(status_code=403, detail="Insufficient permissions")

    try:
        task_id = to_object_id(id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid task id") from exc

    task = await db.tasks.find_one({"_id": task_id})
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    if role == UserRole.PROJECT_MANAGER:
        project = await db.projects.find_one({"_id": task["project_id"]})
        if not project or not has_project_access(current_user, project):
            raise HTTPException(status_code=403, detail="Insufficient permissions")

    await db.tasks.delete_one({"_id": task_id})
    return {"message": "Task deleted"}
