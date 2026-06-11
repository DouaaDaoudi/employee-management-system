from __future__ import annotations

from datetime import datetime, timedelta, timezone

from bson import ObjectId

from app.database import db
from app.utils.security import hash_password


DEFAULT_PASSWORD = "Password123!"

ADMIN_USERS = [
    {"name": "Alex Carter", "email": "admin@acme.com", "role": "admin"},
    {"name": "Morgan Blake", "email": "operations@acme.com", "role": "admin"},
]

PROJECT_MANAGERS = [
    {"name": "Priya Singh", "email": "pm1@acme.com", "role": "project_manager"},
    {"name": "Daniel Kim", "email": "pm2@acme.com", "role": "project_manager"},
    {"name": "Sofia Martinez", "email": "pm3@acme.com", "role": "project_manager"},
    {"name": "Noah Johnson", "email": "pm4@acme.com", "role": "project_manager"},
]

EMPLOYEES = [
    {
        "name": f"Employee {index}",
        "email": f"employee{index}@acme.com",
        "role": "employee",
    }
    for index in range(1, 16)
]

PROJECT_NAMES = [
    "Database Modernization",
    "Authentication API",
    "Client Portal Redesign",
    "Budget Tracking Module",
    "Reporting Dashboard",
    "Mobile Task Companion",
    "Deployment Pipeline",
    "Employee Workload System",
    "Vendor Integration",
    "Security Audit",
    "Data Migration",
    "Notification Service",
]

PROJECT_DESCRIPTIONS = {
    "Database Modernization": "Refactor storage layer, indexing strategy, and query performance baselines.",
    "Authentication API": "Deliver secure authentication flows and token lifecycle management.",
    "Client Portal Redesign": "Modernize customer-facing portal UX and self-service workflows.",
    "Budget Tracking Module": "Introduce budget planning, spend alerts, and reconciliation logic.",
    "Reporting Dashboard": "Build executive reporting with project health and budget insights.",
    "Mobile Task Companion": "Enable mobile-first task capture, updates, and notifications.",
    "Deployment Pipeline": "Automate build, test, release and rollback across environments.",
    "Employee Workload System": "Surface team capacity planning and allocation visibility.",
    "Vendor Integration": "Integrate third-party systems for procurement and service updates.",
    "Security Audit": "Conduct remediation-driven security review across APIs and infrastructure.",
    "Data Migration": "Migrate historical operational data into the modern data platform.",
    "Notification Service": "Centralize email, in-app, and system notification workflows.",
}

PROJECT_DEPENDENCIES = {
    "Authentication API": ["Database Modernization"],
    "Client Portal Redesign": ["Authentication API"],
    "Reporting Dashboard": ["Budget Tracking Module"],
    "Deployment Pipeline": ["Client Portal Redesign", "Security Audit"],
    "Notification Service": ["Vendor Integration"],
    "Employee Workload System": ["Data Migration"],
}

STATUS_SEQUENCE = [
    "in_progress",
    "blocked",
    "in_progress",
    "completed",
    "review",
    "in_progress",
    "blocked",
    "todo",
    "in_progress",
    "review",
    "in_progress",
    "todo",
]

BUDGET_CATEGORIES = [
    "Infrastructure",
    "Security",
    "UI/UX",
    "Finance",
    "Analytics",
    "Mobile",
    "DevOps",
    "Operations",
    "Integration",
    "Compliance",
    "Data",
    "Messaging",
]

BUDGET_AMOUNTS = [
    120000,
    95000,
    110000,
    70000,
    88000,
    65000,
    90000,
    72000,
    78000,
    60000,
    105000,
    68000,
]

SPENT_RATIOS = [0.64, 0.42, 0.58, 0.33, 0.71, 0.47, 0.55, 0.29, 0.61, 0.38, 0.49, 0.44]


def _build_seed_user_docs(now: datetime) -> list[dict]:
    password_hash = hash_password(DEFAULT_PASSWORD)
    users = ADMIN_USERS + PROJECT_MANAGERS + EMPLOYEES
    return [
        {
            "name": user["name"],
            "email": user["email"],
            "role": user["role"],
            "password_hash": password_hash,
            "is_demo": True,
            "created_at": now,
            "updated_at": now,
        }
        for user in users
    ]


async def _seed_users(now: datetime) -> dict[str, ObjectId]:
    user_docs = _build_seed_user_docs(now)
    await db.users.insert_many(user_docs)

    users = await db.users.find({"is_demo": True, "email": {"$in": [doc["email"] for doc in user_docs]}}).to_list(length=200)
    return {user["email"]: user["_id"] for user in users}


def _project_dates(now: datetime, index: int) -> tuple[datetime, datetime]:
    start = now - timedelta(days=35 - (index * 2))
    if index % 4 == 0:
        due = now - timedelta(days=3 + index)
    elif index % 4 == 1:
        due = now + timedelta(days=2)
    else:
        due = now + timedelta(days=10 + index)
    return start, due


async def _seed_projects(now: datetime, user_id_by_email: dict[str, ObjectId]) -> tuple[dict[str, ObjectId], int]:
    admin_ids = [user_id_by_email[item["email"]] for item in ADMIN_USERS]
    pm_ids = [user_id_by_email[item["email"]] for item in PROJECT_MANAGERS]

    project_docs = []
    for index, project_name in enumerate(PROJECT_NAMES):
        start_date, due_date = _project_dates(now, index)
        project_docs.append(
            {
                "name": project_name,
                "description": PROJECT_DESCRIPTIONS[project_name],
                "status": STATUS_SEQUENCE[index],
                "progress": min(95, 20 + (index * 6)),
                "start_date": start_date,
                "due_date": due_date,
                "depends_on": [],
                "created_by": admin_ids[index % len(admin_ids)],
                "assigned_manager_id": pm_ids[index % len(pm_ids)],
                "created_at": now - timedelta(days=45 - index),
                "updated_at": now,
                "is_demo": True,
            }
        )

    result = await db.projects.insert_many(project_docs)
    project_ids = result.inserted_ids
    project_id_by_name = {name: project_ids[index] for index, name in enumerate(PROJECT_NAMES)}

    dependency_links = 0
    for project_name, dependency_names in PROJECT_DEPENDENCIES.items():
        dependency_links += len(dependency_names)
        await db.projects.update_one(
            {"_id": project_id_by_name[project_name]},
            {"$set": {"depends_on": [project_id_by_name[name] for name in dependency_names]}},
        )

    return project_id_by_name, dependency_links


async def _seed_budgets(now: datetime, project_id_by_name: dict[str, ObjectId]) -> int:
    budget_docs = []
    for index, project_name in enumerate(PROJECT_NAMES):
        amount = float(BUDGET_AMOUNTS[index])
        spent = round(amount * SPENT_RATIOS[index], 2)
        budget_docs.append(
            {
                "project_id": project_id_by_name[project_name],
                "amount": amount,
                "spent": spent,
                "category": BUDGET_CATEGORIES[index],
                "created_at": now - timedelta(days=20 - index),
                "updated_at": now,
                "is_demo": True,
            }
        )

    await db.budgets.insert_many(budget_docs)
    return len(budget_docs)


def _task_due_date(now: datetime, project_index: int, task_index: int) -> datetime:
    if task_index == 1:
        return now + timedelta(days=1 + (project_index % 2))  # due soon
    if task_index == 3 and project_index % 3 == 0:
        return now - timedelta(days=2 + project_index)  # overdue
    if task_index == 0:
        return now - timedelta(days=12 - (project_index % 5))
    return now + timedelta(days=5 + project_index + task_index)


def _task_status(project_index: int, task_index: int) -> str:
    if task_index == 0:
        return "completed"
    if task_index == 1:
        return "in_progress"
    if task_index == 2:
        return "review"
    if task_index == 3:
        return "overdue" if project_index % 3 == 0 else "todo"
    return "blocked"


def _task_priority(project_index: int, task_index: int) -> str:
    values = ["high", "medium", "low"]
    return values[(project_index + task_index) % len(values)]


async def _seed_tasks_and_assignments(
    now: datetime,
    project_id_by_name: dict[str, ObjectId],
    user_id_by_email: dict[str, ObjectId],
) -> tuple[int, int]:
    employee_ids = [user_id_by_email[item["email"]] for item in EMPLOYEES]

    task_docs: list[dict] = []
    task_meta: list[dict] = []

    for project_index, project_name in enumerate(PROJECT_NAMES):
        project_id = project_id_by_name[project_name]
        for task_index in range(5):
            assignee = employee_ids[(project_index * 5 + task_index) % len(employee_ids)]
            title_prefix = [
                "Planning",
                "Core Build",
                "Validation",
                "Rollout Prep",
                "Dependency Integration",
            ][task_index]
            title = f"{title_prefix} - {project_name}"
            status = _task_status(project_index, task_index)
            due_date = _task_due_date(now, project_index, task_index)

            task_docs.append(
                {
                    "project_id": project_id,
                    "title": title,
                    "description": f"{title_prefix} activities for {project_name} delivery milestone.",
                    "status": status,
                    "priority": _task_priority(project_index, task_index),
                    "assigned_to": assignee,
                    "due_date": due_date,
                    "blocked_by_task_id": None,
                    "blocked_by_project_id": None,
                    "dependency_note": None,
                    "created_at": now - timedelta(days=18 - project_index),
                    "updated_at": now,
                    "is_demo": True,
                }
            )
            task_meta.append({"project_name": project_name, "task_index": task_index})

    result = await db.tasks.insert_many(task_docs)
    task_ids = result.inserted_ids

    core_task_by_project: dict[str, ObjectId] = {}
    blocked_task_ids: dict[str, ObjectId] = {}

    for index, task_id in enumerate(task_ids):
        meta = task_meta[index]
        if meta["task_index"] == 1:
            core_task_by_project[meta["project_name"]] = task_id
        if meta["task_index"] == 4:
            blocked_task_ids[meta["project_name"]] = task_id

    task_dependency_links = 0
    for project_name in PROJECT_NAMES:
        blocked_task_id = blocked_task_ids[project_name]
        dependency_names = PROJECT_DEPENDENCIES.get(project_name, [])

        if dependency_names:
            blocker_project_name = dependency_names[0]
            blocker_task_id = core_task_by_project[blocker_project_name]
            blocker_project_id = project_id_by_name[blocker_project_name]
            note = f"Waiting for {blocker_project_name} core build completion"
        else:
            blocker_task_id = core_task_by_project[project_name]
            blocker_project_id = project_id_by_name[project_name]
            note = "Waiting for internal core build completion"

        task_dependency_links += 1
        await db.tasks.update_one(
            {"_id": blocked_task_id},
            {
                "$set": {
                    "blocked_by_task_id": blocker_task_id,
                    "blocked_by_project_id": blocker_project_id,
                    "dependency_note": note,
                }
            },
        )

    assignment_docs = []
    for index, task_doc in enumerate(task_docs):
        assignment_docs.append(
            {
                "user_id": task_doc["assigned_to"],
                "project_id": task_doc["project_id"],
                "task_id": task_ids[index],
                "role": "contributor",
                "created_at": now,
                "updated_at": now,
                "is_demo": True,
            }
        )

    await db.assignments.insert_many(assignment_docs)
    return len(task_docs), task_dependency_links


async def seed_demo_data() -> dict:
    demo_exists = await db.users.count_documents({"is_demo": True})
    if demo_exists > 0:
        return {
            "message": "Demo data already exists",
            "users_created": 0,
            "projects_created": 0,
            "tasks_created": 0,
            "budgets_created": 0,
            "dependencies_created": 0,
        }

    now = datetime.now(timezone.utc)

    user_id_by_email = await _seed_users(now)
    project_id_by_name, project_dependency_links = await _seed_projects(now, user_id_by_email)
    budgets_created = await _seed_budgets(now, project_id_by_name)
    tasks_created, task_dependency_links = await _seed_tasks_and_assignments(now, project_id_by_name, user_id_by_email)

    return {
        "message": "Large demo data seeded",
        "users_created": len(ADMIN_USERS) + len(PROJECT_MANAGERS) + len(EMPLOYEES),
        "projects_created": len(PROJECT_NAMES),
        "tasks_created": tasks_created,
        "budgets_created": budgets_created,
        "dependencies_created": project_dependency_links + task_dependency_links,
        "default_password": DEFAULT_PASSWORD,
    }


async def clear_demo_data() -> dict:
    assignments = await db.assignments.delete_many({"is_demo": True})
    budgets = await db.budgets.delete_many({"is_demo": True})
    tasks = await db.tasks.delete_many({"is_demo": True})
    projects = await db.projects.delete_many({"is_demo": True})
    users = await db.users.delete_many({"is_demo": True})

    return {
        "message": "Demo data cleared",
        "users_deleted": users.deleted_count,
        "projects_deleted": projects.deleted_count,
        "tasks_deleted": tasks.deleted_count,
        "budgets_deleted": budgets.deleted_count,
        "assignments_deleted": assignments.deleted_count,
    }
