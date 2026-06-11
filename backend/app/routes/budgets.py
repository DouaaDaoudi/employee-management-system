from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException

from app.database import db
from app.schemas.budget import BudgetCreate, BudgetUpdate
from app.schemas.user import UserRole
from app.utils.dependencies import get_current_user, get_user_role, has_project_access, user_id_str
from app.utils.serializers import serialize_doc, to_object_id


router = APIRouter()


def _serialize_budget(budget: dict) -> dict:
    serialized = serialize_doc(budget)
    serialized["project_id"] = str(budget["project_id"])
    return serialized


async def _employee_project_ids(user_id: str) -> list[str]:
    tasks = await db.tasks.find({"assigned_to": to_object_id(user_id)}).to_list(length=2000)
    return list({str(task["project_id"]) for task in tasks})


@router.post("/")
async def create_budget(payload: BudgetCreate, current_user: dict = Depends(get_current_user)) -> dict:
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

    result = await db.budgets.insert_one(
        {
            "project_id": project_id,
            "amount": payload.amount,
            "spent": payload.spent,
            "category": payload.category,
            "created_at": datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc),
        }
    )
    created = await db.budgets.find_one({"_id": result.inserted_id})
    return _serialize_budget(created)


@router.get("/")
async def list_budgets(current_user: dict = Depends(get_current_user)) -> list[dict]:
    role = get_user_role(current_user)

    if role == UserRole.ADMIN:
        budgets = await db.budgets.find({}).to_list(length=2000)
        return [_serialize_budget(item) for item in budgets]

    if role == UserRole.PROJECT_MANAGER:
        projects = await db.projects.find(
            {
                "$or": [
                    {"assigned_manager_id": current_user["_id"]},
                    {"created_by": current_user["_id"]},
                ]
            }
        ).to_list(length=1000)
        project_ids = [project["_id"] for project in projects]
        budgets = await db.budgets.find({"project_id": {"$in": project_ids}}).to_list(length=2000)
        return [_serialize_budget(item) for item in budgets]

    assigned_ids = set(await _employee_project_ids(user_id_str(current_user)))
    budgets = await db.budgets.find({}).to_list(length=2000)
    return [_serialize_budget(item) for item in budgets if str(item["project_id"]) in assigned_ids]


@router.get("/project/{project_id}")
async def list_budgets_by_project(project_id: str, current_user: dict = Depends(get_current_user)) -> list[dict]:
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

    budgets = await db.budgets.find({"project_id": oid}).to_list(length=2000)
    return [_serialize_budget(item) for item in budgets]


@router.put("/{id}")
async def update_budget(id: str, payload: BudgetUpdate, current_user: dict = Depends(get_current_user)) -> dict:
    role = get_user_role(current_user)
    if role not in {UserRole.ADMIN, UserRole.PROJECT_MANAGER}:
        raise HTTPException(status_code=403, detail="Insufficient permissions")

    try:
        budget_id = to_object_id(id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid budget id") from exc

    budget = await db.budgets.find_one({"_id": budget_id})
    if not budget:
        raise HTTPException(status_code=404, detail="Budget not found")

    if role == UserRole.PROJECT_MANAGER:
        project = await db.projects.find_one({"_id": budget["project_id"]})
        if not project or not has_project_access(current_user, project):
            raise HTTPException(status_code=403, detail="Insufficient permissions")

    update_data = payload.model_dump(exclude_unset=True)
    update_data["updated_at"] = datetime.now(timezone.utc)
    await db.budgets.update_one({"_id": budget_id}, {"$set": update_data})
    updated = await db.budgets.find_one({"_id": budget_id})
    return _serialize_budget(updated)
