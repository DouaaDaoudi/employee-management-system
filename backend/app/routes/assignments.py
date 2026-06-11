from fastapi import APIRouter, Depends, HTTPException

from app.database import db
from app.schemas.assignment import AssignmentCreate
from app.schemas.user import UserRole
from app.utils.dependencies import get_current_user, get_user_role, has_project_access, user_id_str
from app.utils.serializers import serialize_doc, to_object_id


router = APIRouter()


def _serialize_assignment(item: dict) -> dict:
    serialized = serialize_doc(item)
    serialized["user_id"] = str(item["user_id"])
    serialized["project_id"] = str(item["project_id"])
    serialized["task_id"] = str(item["task_id"]) if item.get("task_id") else None
    return serialized


async def _employee_project_ids(user_id: str) -> list[str]:
    tasks = await db.tasks.find({"assigned_to": to_object_id(user_id)}).to_list(length=2000)
    return list({str(task["project_id"]) for task in tasks})


@router.post("/")
async def create_assignment(payload: AssignmentCreate, current_user: dict = Depends(get_current_user)) -> dict:
    role = get_user_role(current_user)
    if role not in {UserRole.ADMIN, UserRole.PROJECT_MANAGER}:
        raise HTTPException(status_code=403, detail="Insufficient permissions")

    try:
        user_id = to_object_id(payload.user_id)
        project_id = to_object_id(payload.project_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid user or project id") from exc

    project = await db.projects.find_one({"_id": project_id})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    if role == UserRole.PROJECT_MANAGER and not has_project_access(current_user, project):
        raise HTTPException(status_code=403, detail="Insufficient permissions")

    task_id = None
    if payload.task_id:
        try:
            task_id = to_object_id(payload.task_id)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Invalid task id") from exc

    result = await db.assignments.insert_one(
        {
            "user_id": user_id,
            "project_id": project_id,
            "task_id": task_id,
            "role": payload.role,
        }
    )
    created = await db.assignments.find_one({"_id": result.inserted_id})
    return _serialize_assignment(created)


@router.get("/")
async def list_assignments(current_user: dict = Depends(get_current_user)) -> list[dict]:
    role = get_user_role(current_user)

    if role == UserRole.ADMIN:
        items = await db.assignments.find({}).to_list(length=2000)
        return [_serialize_assignment(item) for item in items]

    if role == UserRole.EMPLOYEE:
        items = await db.assignments.find({"user_id": current_user["_id"]}).to_list(length=2000)
        return [_serialize_assignment(item) for item in items]

    projects = await db.projects.find(
        {
            "$or": [
                {"assigned_manager_id": current_user["_id"]},
                {"created_by": current_user["_id"]},
            ]
        }
    ).to_list(length=1000)
    project_ids = [project["_id"] for project in projects]
    items = await db.assignments.find({"project_id": {"$in": project_ids}}).to_list(length=2000)
    return [_serialize_assignment(item) for item in items]


@router.get("/project/{project_id}")
async def list_assignments_by_project(project_id: str, current_user: dict = Depends(get_current_user)) -> list[dict]:
    try:
        project_oid = to_object_id(project_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid project id") from exc

    project = await db.projects.find_one({"_id": project_oid})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    assigned_ids = None
    if get_user_role(current_user) == UserRole.EMPLOYEE:
        assigned_ids = await _employee_project_ids(user_id_str(current_user))
    if not has_project_access(current_user, project, assigned_ids):
        raise HTTPException(status_code=403, detail="Insufficient permissions")

    items = await db.assignments.find({"project_id": project_oid}).to_list(length=2000)
    return [_serialize_assignment(item) for item in items]
