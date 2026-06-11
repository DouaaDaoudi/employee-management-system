from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, HTTPException

from app.database import db
from app.utils.security import hash_password


router = APIRouter()


@router.post("/demo")
async def seed_demo_data() -> dict:
    existing = await db.users.count_documents({})
    if existing > 0:
        raise HTTPException(status_code=400, detail="Demo seed only allowed on empty database")

    now = datetime.now(timezone.utc)

    admin = {"name": "Admin User", "email": "admin@demo.com", "password_hash": hash_password("Admin123!"), "role": "admin"}
    manager = {"name": "Project Manager", "email": "manager@demo.com", "password_hash": hash_password("Manager123!"), "role": "project_manager"}
    employees = [
        {"name": "Employee One", "email": "emp1@demo.com", "password_hash": hash_password("Employee123!"), "role": "employee"},
        {"name": "Employee Two", "email": "emp2@demo.com", "password_hash": hash_password("Employee123!"), "role": "employee"},
        {"name": "Employee Three", "email": "emp3@demo.com", "password_hash": hash_password("Employee123!"), "role": "employee"},
    ]

    admin_id = (await db.users.insert_one(admin)).inserted_id
    manager_id = (await db.users.insert_one(manager)).inserted_id
    employee_ids = []
    for employee in employees:
        employee_ids.append((await db.users.insert_one(employee)).inserted_id)

    projects = [
        {
            "name": "Core Platform Upgrade",
            "description": "Upgrade core service APIs and dependency versions.",
            "status": "in_progress",
            "progress": 68,
            "start_date": now - timedelta(days=12),
            "due_date": now + timedelta(days=5),
            "depends_on": [],
            "created_by": admin_id,
            "assigned_manager_id": manager_id,
            "created_at": now - timedelta(days=12),
        },
        {
            "name": "Billing Revamp",
            "description": "Refactor billing workflows and budget controls.",
            "status": "not_started",
            "progress": 20,
            "start_date": now - timedelta(days=8),
            "due_date": now + timedelta(days=2),
            "depends_on": [],
            "created_by": admin_id,
            "assigned_manager_id": manager_id,
            "created_at": now - timedelta(days=8),
        },
        {
            "name": "Employee Mobile App",
            "description": "Mobile task updates and approvals.",
            "status": "in_progress",
            "progress": 45,
            "start_date": now - timedelta(days=6),
            "due_date": now - timedelta(days=1),
            "depends_on": [],
            "created_by": manager_id,
            "assigned_manager_id": manager_id,
            "created_at": now - timedelta(days=6),
        },
        {
            "name": "Analytics Pipeline",
            "description": "Project KPI and reporting data pipeline.",
            "status": "not_started",
            "progress": 5,
            "start_date": now - timedelta(days=3),
            "due_date": now + timedelta(days=12),
            "depends_on": [],
            "created_by": manager_id,
            "assigned_manager_id": manager_id,
            "created_at": now - timedelta(days=3),
        },
    ]

    project_ids = []
    for project in projects:
        project_ids.append((await db.projects.insert_one(project)).inserted_id)

    await db.projects.update_one({"_id": project_ids[1]}, {"$set": {"depends_on": [project_ids[0]]}})
    await db.projects.update_one({"_id": project_ids[3]}, {"$set": {"depends_on": [project_ids[1], project_ids[2]]}})

    task_data = [
        {
            "project_id": project_ids[0],
            "title": "API auth migration",
            "description": "Move endpoints to unified auth middleware.",
            "status": "in_progress",
            "priority": "high",
            "assigned_to": employee_ids[0],
            "due_date": now + timedelta(days=1),
            "created_at": now - timedelta(days=5),
            "updated_at": now - timedelta(hours=2),
        },
        {
            "project_id": project_ids[0],
            "title": "Regression QA run",
            "description": "Validate auth and role permissions.",
            "status": "review",
            "priority": "medium",
            "assigned_to": employee_ids[1],
            "due_date": now + timedelta(days=2),
            "created_at": now - timedelta(days=4),
            "updated_at": now - timedelta(hours=3),
        },
        {
            "project_id": project_ids[1],
            "title": "Budget line mapping",
            "description": "Map old categories to new chart of accounts.",
            "status": "todo",
            "priority": "medium",
            "assigned_to": employee_ids[2],
            "due_date": now + timedelta(days=3),
            "created_at": now - timedelta(days=2),
            "updated_at": now - timedelta(hours=6),
        },
        {
            "project_id": project_ids[2],
            "title": "Push notifications",
            "description": "Implement task due reminders.",
            "status": "in_progress",
            "priority": "high",
            "assigned_to": employee_ids[0],
            "due_date": now - timedelta(days=2),
            "created_at": now - timedelta(days=6),
            "updated_at": now - timedelta(hours=8),
        },
        {
            "project_id": project_ids[3],
            "title": "Data ingestion skeleton",
            "description": "Scaffold initial ingestion workers.",
            "status": "completed",
            "priority": "low",
            "assigned_to": employee_ids[1],
            "due_date": now + timedelta(days=6),
            "created_at": now - timedelta(days=2),
            "updated_at": now - timedelta(hours=1),
        },
    ]

    task_ids = []
    for task in task_data:
        task_ids.append((await db.tasks.insert_one(task)).inserted_id)

    assignment_data = [
        {"user_id": employee_ids[0], "project_id": project_ids[0], "task_id": task_ids[0], "role": "developer"},
        {"user_id": employee_ids[1], "project_id": project_ids[0], "task_id": task_ids[1], "role": "qa"},
        {"user_id": employee_ids[2], "project_id": project_ids[1], "task_id": task_ids[2], "role": "analyst"},
        {"user_id": employee_ids[0], "project_id": project_ids[2], "task_id": task_ids[3], "role": "mobile"},
        {"user_id": employee_ids[1], "project_id": project_ids[3], "task_id": task_ids[4], "role": "data"},
    ]
    for assignment in assignment_data:
        await db.assignments.insert_one(assignment)

    budget_data = [
        {"project_id": project_ids[0], "amount": 80000, "spent": 47000, "category": "Engineering", "created_at": now - timedelta(days=10), "updated_at": now - timedelta(days=1)},
        {"project_id": project_ids[1], "amount": 50000, "spent": 12000, "category": "Finance", "created_at": now - timedelta(days=7), "updated_at": now - timedelta(days=1)},
        {"project_id": project_ids[2], "amount": 65000, "spent": 61000, "category": "Mobile", "created_at": now - timedelta(days=5), "updated_at": now - timedelta(hours=10)},
        {"project_id": project_ids[3], "amount": 40000, "spent": 9000, "category": "Data", "created_at": now - timedelta(days=3), "updated_at": now - timedelta(hours=3)},
    ]
    for budget in budget_data:
        await db.budgets.insert_one(budget)

    return {
        "message": "Demo data seeded",
        "credentials": {
            "admin": {"email": "admin@demo.com", "password": "Admin123!"},
            "project_manager": {"email": "manager@demo.com", "password": "Manager123!"},
            "employees": [
                {"email": "emp1@demo.com", "password": "Employee123!"},
                {"email": "emp2@demo.com", "password": "Employee123!"},
                {"email": "emp3@demo.com", "password": "Employee123!"},
            ],
        },
    }
