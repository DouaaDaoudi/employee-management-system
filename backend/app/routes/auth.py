from fastapi import APIRouter, Depends, HTTPException, status

from app.database import db
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse
from app.utils.dependencies import get_current_user
from app.utils.security import create_access_token, hash_password, verify_password
from app.utils.serializers import serialize_doc


router = APIRouter()


@router.post("/register", response_model=TokenResponse)
async def register(payload: RegisterRequest) -> TokenResponse:
    existing_user = await db.users.find_one({"email": payload.email})
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )

    new_user = {
        "name": payload.name,
        "email": payload.email,
        "password_hash": hash_password(payload.password),
        "role": payload.role.value,
    }
    result = await db.users.insert_one(new_user)
    token = create_access_token(str(result.inserted_id))
    return TokenResponse(access_token=token)


@router.post("/login", response_model=TokenResponse)
async def login(payload: LoginRequest) -> TokenResponse:
    user = await db.users.find_one({"email": payload.email})
    serialized = serialize_doc(user)
    if not user or not verify_password(payload.password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    token = create_access_token(serialized["id"])
    return TokenResponse(access_token=token)


@router.get("/me")
async def me(current_user: dict = Depends(get_current_user)) -> dict:
    serialized = serialize_doc(current_user)
    serialized.pop("password_hash", None)
    return serialized
