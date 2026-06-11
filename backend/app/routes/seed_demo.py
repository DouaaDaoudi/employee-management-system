from fastapi import APIRouter

from app.seed_demo import clear_demo_data, seed_demo_data


router = APIRouter()


@router.post("/seed-demo")
async def seed_demo_route() -> dict:
    return await seed_demo_data()


@router.delete("/seed-demo")
async def clear_seed_demo_route() -> dict:
    return await clear_demo_data()
