from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends

from app.database import db
from app.schemas.user import UserRole
from app.services.project_service import get_dependency_status, get_effective_project_status
from app.utils.dependencies import get_current_user, get_user_role


router = APIRouter()


def _is_due_soon(due_date: datetime | None, completed: bool) -> bool:
    if not due_date or completed:
        return False
    now = datetime.now(timezone.utc)
    if due_date.tzinfo is None:
        due_date = due_date.replace(tzinfo=timezone.utc)
    return now <= due_date <= now + timedelta(days=3)


def _is_overdue(due_date: datetime | None, completed: bool) -> bool:
    if not due_date or completed:
        return False
    now = datetime.now(timezone.utc)
    if due_date.tzinfo is None:
        due_date = due_date.replace(tzinfo=timezone.utc)
    return due_date < now


async def _projects_for_user(current_user: dict, role: UserRole) -> list[dict]:
    if role == UserRole.ADMIN:
        return await db.projects.find({}).to_list(length=2000)
    if role == UserRole.PROJECT_MANAGER:
        return await db.projects.find(
            {
                "$or": [
                    {"assigned_manager_id": current_user["_id"]},
                    {"created_by": current_user["_id"]},
                ]
            }
        ).to_list(length=2000)

    tasks = await db.tasks.find({"assigned_to": current_user["_id"]}).to_list(length=2000)
    project_ids = list({task["project_id"] for task in tasks})
    return await db.projects.find({"_id": {"$in": project_ids}}).to_list(length=2000)


@router.get("/summary")
async def summary(current_user: dict = Depends(get_current_user)) -> dict:
    role = get_user_role(current_user)

    if role == UserRole.ADMIN:
        users = await db.users.find({}).to_list(length=2000)
        projects = await db.projects.find({}).to_list(length=2000)
        budgets = await db.budgets.find({}).to_list(length=2000)

        blocked_projects = 0
        completed_projects = 0
        overdue_projects = 0
        for project in projects:
            dependency_status = await get_dependency_status(db, project)
            effective = get_effective_project_status(project, dependency_status["is_blocked"])
            if effective == "blocked":
                blocked_projects += 1
            if effective == "completed":
                completed_projects += 1
            if effective == "overdue":
                overdue_projects += 1

        return {
            "role": role.value,
            "total_users": len(users),
            "total_project_managers": len([u for u in users if u.get("role") == UserRole.PROJECT_MANAGER.value]),
            "total_employees": len([u for u in users if u.get("role") == UserRole.EMPLOYEE.value]),
            "total_projects": len(projects),
            "completed_projects": completed_projects,
            "blocked_projects": blocked_projects,
            "overdue_projects": overdue_projects,
            "total_budget": sum(item.get("amount", 0) for item in budgets),
            "budget_spent": sum(item.get("spent", 0) for item in budgets),
        }

    if role == UserRole.PROJECT_MANAGER:
        my_projects = await _projects_for_user(current_user, role)
        project_ids = [project["_id"] for project in my_projects]
        budgets = await db.budgets.find({"project_id": {"$in": project_ids}}).to_list(length=2000)
        assignments = await db.assignments.find({"project_id": {"$in": project_ids}}).to_list(length=2000)

        blocked = 0
        completed = 0
        overdue = 0
        for project in my_projects:
            dependency_status = await get_dependency_status(db, project)
            effective = get_effective_project_status(project, dependency_status["is_blocked"])
            if effective == "blocked":
                blocked += 1
            if effective == "completed":
                completed += 1
            if effective == "overdue":
                overdue += 1

        return {
            "role": role.value,
            "my_projects": len(my_projects),
            "completed_projects": completed,
            "blocked_projects": blocked,
            "overdue_projects": overdue,
            "assigned_employees": len({str(item["user_id"]) for item in assignments}),
            "total_budget": sum(item.get("amount", 0) for item in budgets),
            "budget_spent": sum(item.get("spent", 0) for item in budgets),
        }

    my_tasks = await db.tasks.find({"assigned_to": current_user["_id"]}).to_list(length=2000)
    my_projects = await _projects_for_user(current_user, role)

    due_soon = 0
    overdue = 0
    completed = 0
    for task in my_tasks:
        is_completed = task.get("status") == "completed"
        if is_completed:
            completed += 1
        if _is_due_soon(task.get("due_date"), is_completed):
            due_soon += 1
        if _is_overdue(task.get("due_date"), is_completed):
            overdue += 1

    project_deadlines = [
        {
            "project_id": str(project["_id"]),
            "name": project.get("name"),
            "due_date": project.get("due_date"),
        }
        for project in my_projects
    ]

    return {
        "role": role.value,
        "my_tasks": len(my_tasks),
        "tasks_due_soon": due_soon,
        "overdue_tasks": overdue,
        "completed_tasks": completed,
        "project_deadlines": project_deadlines,
    }


@router.get("/recent-activity")
async def recent_activity(current_user: dict = Depends(get_current_user)) -> list[dict]:
    role = get_user_role(current_user)
    projects = await _projects_for_user(current_user, role)
    project_ids = [project["_id"] for project in projects]

    tasks = await db.tasks.find({"project_id": {"$in": project_ids}}).sort("updated_at", -1).to_list(length=20)
    budgets = await db.budgets.find({"project_id": {"$in": project_ids}}).sort("updated_at", -1).to_list(length=20)

    activity = []
    for task in tasks:
        activity.append(
            {
                "type": "task",
                "label": f"Task updated: {task.get('title')}",
                "timestamp": task.get("updated_at") or task.get("created_at"),
            }
        )
    for budget in budgets:
        activity.append(
            {
                "type": "budget",
                "label": f"Budget updated: {budget.get('category')}",
                "timestamp": budget.get("updated_at") or budget.get("created_at"),
            }
        )

    activity.sort(key=lambda item: item.get("timestamp") or datetime.min.replace(tzinfo=timezone.utc), reverse=True)
    return activity[:15]


@router.get("/upcoming-deadlines")
async def upcoming_deadlines(current_user: dict = Depends(get_current_user)) -> dict:
    role = get_user_role(current_user)
    projects = await _projects_for_user(current_user, role)
    project_ids = [project["_id"] for project in projects]

    upcoming_projects = []
    for project in projects:
        due_date = project.get("due_date")
        if _is_due_soon(due_date, project.get("status") == "completed"):
            upcoming_projects.append(
                {
                    "id": str(project["_id"]),
                    "name": project.get("name"),
                    "due_date": due_date,
                }
            )

    tasks = await db.tasks.find({"project_id": {"$in": project_ids}}).to_list(length=2000)
    upcoming_tasks = []
    for task in tasks:
        if _is_due_soon(task.get("due_date"), task.get("status") == "completed"):
            upcoming_tasks.append(
                {
                    "id": str(task["_id"]),
                    "title": task.get("title"),
                    "due_date": task.get("due_date"),
                    "status": task.get("status"),
                }
            )

    return {
        "projects": sorted(upcoming_projects, key=lambda item: item["due_date"] or datetime.max.replace(tzinfo=timezone.utc))[:10],
        "tasks": sorted(upcoming_tasks, key=lambda item: item["due_date"] or datetime.max.replace(tzinfo=timezone.utc))[:10],
    }


@router.get("/at-risk")
async def at_risk_projects(current_user: dict = Depends(get_current_user)) -> list[dict]:
    role = get_user_role(current_user)
    projects = await _projects_for_user(current_user, role)

    output = []
    for project in projects:
        dependency_status = await get_dependency_status(db, project)
        effective = get_effective_project_status(project, dependency_status["is_blocked"])
        if effective in {"at_risk", "blocked", "overdue"}:
            output.append(
                {
                    "id": str(project["_id"]),
                    "name": project.get("name"),
                    "status": effective,
                    "due_date": project.get("due_date"),
                }
            )
    return output


@router.get("/charts")
async def dashboard_charts(current_user: dict = Depends(get_current_user)) -> dict:
    role = get_user_role(current_user)
    projects = await _projects_for_user(current_user, role)
    project_ids = [project["_id"] for project in projects]
    tasks = await db.tasks.find({"project_id": {"$in": project_ids}}).to_list(length=2000)
    budgets = await db.budgets.find({"project_id": {"$in": project_ids}}).to_list(length=2000)

    status_counts = {
        "completed": 0,
        "in_progress": 0,
        "not_started": 0,
        "blocked": 0,
        "at_risk": 0,
        "overdue": 0,
    }
    for project in projects:
        dependency_status = await get_dependency_status(db, project)
        effective = get_effective_project_status(project, dependency_status["is_blocked"])
        if effective in status_counts:
            status_counts[effective] += 1

    budget_total = float(sum(item.get("amount", 0) for item in budgets))
    budget_spent = float(sum(item.get("spent", 0) for item in budgets))

    workload_map: dict[str, int] = {}
    user_ids = list({task.get("assigned_to") for task in tasks if task.get("assigned_to")})
    users = await db.users.find({"_id": {"$in": user_ids}}).to_list(length=2000) if user_ids else []
    user_map = {user["_id"]: user for user in users}
    for task in tasks:
        uid = task.get("assigned_to")
        if not uid:
            continue
        name = user_map.get(uid, {}).get("name", "Unknown")
        workload_map[name] = workload_map.get(name, 0) + 1

    progress_chart = [
        {
            "name": project.get("name"),
            "progress": int(project.get("progress", 0)),
        }
        for project in projects
    ]

    return {
        "project_status": [{"name": key, "value": value} for key, value in status_counts.items()],
        "budget": [
            {"name": "Total Budget", "value": budget_total},
            {"name": "Spent", "value": budget_spent},
        ],
        "workload": [{"name": key, "tasks": value} for key, value in workload_map.items()],
        "project_progress": progress_chart,
    }


@router.get("/blocked-dependencies")
async def blocked_dependencies(current_user: dict = Depends(get_current_user)) -> dict:
    role = get_user_role(current_user)
    projects = await _projects_for_user(current_user, role)
    project_ids = [project["_id"] for project in projects]
    tasks = await db.tasks.find({"project_id": {"$in": project_ids}}).to_list(length=3000)

    project_map = {project["_id"]: project for project in projects}
    blocked = []
    for task in tasks:
        blocker = None
        if task.get("blocked_by_task_id"):
            blocker = await db.tasks.find_one({"_id": task.get("blocked_by_task_id")})

        is_blocked = task.get("status") == "blocked" or (blocker and blocker.get("status") != "completed")
        if not is_blocked:
            continue

        blocked_project = project_map.get(task.get("project_id"))
        blocker_project = None
        if task.get("blocked_by_project_id"):
            blocker_project = project_map.get(task.get("blocked_by_project_id"))
            if not blocker_project:
                blocker_project = await db.projects.find_one({"_id": task.get("blocked_by_project_id")})

        blocked.append(
            {
                "task_id": str(task["_id"]),
                "task_name": task.get("title"),
                "task_project_name": blocked_project.get("name") if blocked_project else "Unknown project",
                "blocked_by_task_name": blocker.get("title") if blocker else "Unknown blocker",
                "blocked_by_project_name": blocker_project.get("name") if blocker_project else "Unknown project",
                "blocker_status": blocker.get("status") if blocker else "missing",
                "dependency_note": task.get("dependency_note"),
            }
        )

    blocked.sort(key=lambda item: item.get("task_name") or "")
    return {
        "total_blocked_tasks": len(blocked),
        "top_blocked_tasks": blocked[:5],
        "blocked_relationships": blocked,
    }


@router.get("/workload")
async def workload_by_employee(current_user: dict = Depends(get_current_user)) -> list[dict]:
    charts = await dashboard_charts(current_user)
    return charts["workload"]


@router.get("/budget-summary")
async def budget_summary(current_user: dict = Depends(get_current_user)) -> dict:
    role = get_user_role(current_user)
    projects = await _projects_for_user(current_user, role)
    project_ids = [project["_id"] for project in projects]
    budgets = await db.budgets.find({"project_id": {"$in": project_ids}}).to_list(length=2000)

    total = float(sum(item.get("amount", 0) for item in budgets))
    spent = float(sum(item.get("spent", 0) for item in budgets))
    return {
        "total_budget": total,
        "budget_spent": spent,
        "remaining": total - spent,
    }
