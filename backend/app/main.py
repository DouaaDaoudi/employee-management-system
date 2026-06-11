import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from mangum import Mangum

from app.config import settings
from app.database import client
from app.routes.assignments import router as assignments_router
from app.routes.auth import router as auth_router
from app.routes.budgets import router as budgets_router
from app.routes.dashboard import router as dashboard_router
from app.routes.projects import router as projects_router
from app.routes.seed import router as seed_router
from app.routes.seed_demo import router as seed_demo_router
from app.routes.tasks import router as tasks_router
from app.routes.users import router as users_router


app = FastAPI(title="Project Management API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)


@app.get("/")
async def root() -> dict[str, str]:
    return {"message": "Project Management API is running"}


@app.on_event("shutdown")
async def shutdown_db_client() -> None:
    if not os.getenv("AWS_LAMBDA_FUNCTION_NAME"):
        client.close()


app.include_router(auth_router, prefix="/auth", tags=["Auth"])
app.include_router(users_router, prefix="/users", tags=["Users"])
app.include_router(projects_router, prefix="/projects", tags=["Projects"])
app.include_router(tasks_router, prefix="/tasks", tags=["Tasks"])
app.include_router(assignments_router, prefix="/assignments", tags=["Assignments"])
app.include_router(budgets_router, prefix="/budgets", tags=["Budgets"])
app.include_router(dashboard_router, prefix="/dashboard", tags=["Dashboard"])
app.include_router(seed_router, prefix="/seed", tags=["Seed"])
app.include_router(seed_demo_router, tags=["Demo Seed"])

# Mangum handler for AWS Lambda
handler = Mangum(app)
