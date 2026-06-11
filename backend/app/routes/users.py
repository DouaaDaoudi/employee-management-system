from fastapi import APIRouter, Depends, HTTPException, status

from app.database import db
from app.schemas.user import UserCreate, UserRole
from app.utils.dependencies import get_current_user, get_user_role, require_roles, user_id_str
from app.utils.security import hash_password
from app.utils.serializers import serialize_doc, serialize_docs, to_object_id


router = APIRouter()


@router.post("/", dependencies=[Depends(require_roles(UserRole.ADMIN))])
async def create_user(payload: UserCreate, _: dict = Depends(get_current_user)) -> dict:
    existing_user = await db.users.find_one({"email": payload.email})
    if existing_user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")

    result = await db.users.insert_one(
        {
            "name": payload.name,
            "email": payload.email,
            "password_hash": hash_password(payload.password),
            "role": payload.role.value,
        }
    )
    created = await db.users.find_one({"_id": result.inserted_id})
    serialized = serialize_doc(created)
    serialized.pop("password_hash", None)
    return serialized


@router.get("/")
async def list_users(current_user: dict = Depends(get_current_user)) -> list[dict]:
    role = get_user_role(current_user)
    query: dict = {}
    if role == UserRole.PROJECT_MANAGER:
        query = {"role": UserRole.EMPLOYEE.value}
    if role == UserRole.EMPLOYEE:
        query = {"_id": current_user["_id"]}

    users = await db.users.find(query).to_list(length=1000)
    serialized = serialize_docs(users)
    for user in serialized:
        user.pop("password_hash", None)
    return serialized


@router.get("/options")
async def list_user_options(current_user: dict = Depends(get_current_user)) -> dict:
    users = await list_users(current_user)
    managers = [item for item in users if item.get("role") == UserRole.PROJECT_MANAGER.value]
    employees = [item for item in users if item.get("role") == UserRole.EMPLOYEE.value]
    return {
        "managers": [{"id": item["id"], "name": item["name"]} for item in managers],
        "employees": [{"id": item["id"], "name": item["name"]} for item in employees],
    }


@router.get("/{id}")
async def get_user(id: str, current_user: dict = Depends(get_current_user)) -> dict:
    try:
        user = await db.users.find_one({"_id": to_object_id(id)})
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid user id") from exc

    serialized = serialize_doc(user)
    if not serialized:
        raise HTTPException(status_code=404, detail="User not found")

    role = get_user_role(current_user)
    is_self = user_id_str(current_user) == serialized["id"]
    if role == UserRole.EMPLOYEE and not is_self:
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    if role == UserRole.PROJECT_MANAGER and serialized.get("role") != UserRole.EMPLOYEE.value and not is_self:
        raise HTTPException(status_code=403, detail="Insufficient permissions")

    serialized.pop("password_hash", None)
    return serialized


@router.put("/{id}", dependencies=[Depends(require_roles(UserRole.ADMIN))])
async def update_user(id: str, payload: dict, _: dict = Depends(get_current_user)) -> dict:
    try:
        uid = to_object_id(id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid user id") from exc

    update_data = {k: v for k, v in payload.items() if k in {"name", "email", "role", "password"}}
    if "password" in update_data:
        update_data["password_hash"] = hash_password(update_data.pop("password"))

    if "role" in update_data:
        try:
            update_data["role"] = UserRole(update_data["role"]).value
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Invalid role") from exc

    await db.users.update_one({"_id": uid}, {"$set": update_data})
    updated = await db.users.find_one({"_id": uid})
    if not updated:
        raise HTTPException(status_code=404, detail="User not found")

    serialized = serialize_doc(updated)
    serialized.pop("password_hash", None)
    return serialized


@router.delete("/{id}", dependencies=[Depends(require_roles(UserRole.ADMIN))])
async def delete_user(id: str, current_user: dict = Depends(get_current_user)) -> dict:
    try:
        uid = to_object_id(id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid user id") from exc

    if uid == current_user["_id"]:
        raise HTTPException(status_code=400, detail="Admin cannot delete own account")

    result = await db.users.delete_one({"_id": uid})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    return {"message": "User deleted"}
