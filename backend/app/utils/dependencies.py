from collections.abc import Iterable

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from bson import ObjectId
import jwt

from app.config import settings
from app.database import db
from app.schemas.user import UserRole


security = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> dict:
    token = credentials.credentials
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token",
        ) from exc

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token",
        )

    if not ObjectId.is_valid(user_id):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token",
        )

    user = await db.users.find_one({"_id": ObjectId(user_id)})
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User no longer exists",
        )

    return user


def get_user_role(user: dict) -> UserRole:
    role = user.get("role", UserRole.EMPLOYEE.value)
    try:
        return UserRole(role)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid user role",
        ) from exc


def require_roles(*roles: UserRole):
    allowed = set(roles)

    async def role_dependency(current_user: dict = Depends(get_current_user)) -> dict:
        user_role = get_user_role(current_user)
        if user_role not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions",
            )
        return current_user

    return role_dependency


def user_id_str(user: dict) -> str:
    return str(user["_id"])


def has_project_access(user: dict, project: dict, assigned_project_ids: Iterable[str] | None = None) -> bool:
    role = get_user_role(user)
    uid = user_id_str(user)
    if role == UserRole.ADMIN:
        return True
    if role == UserRole.PROJECT_MANAGER:
        created_by = str(project.get("created_by")) if project.get("created_by") else ""
        assigned_manager = str(project.get("assigned_manager_id")) if project.get("assigned_manager_id") else ""
        return uid == created_by or uid == assigned_manager
    if role == UserRole.EMPLOYEE:
        if assigned_project_ids is None:
            return False
        return str(project["_id"]) in set(assigned_project_ids)
    return False
