from datetime import datetime, timedelta, timezone

from app.schemas.project import ProjectStatus
from app.utils.serializers import serialize_doc


async def get_dependency_status(db, project: dict) -> dict:
    dependencies = project.get("depends_on", [])
    if not dependencies:
        return {
            "depends_on": [],
            "is_blocked": False,
            "blocking_dependencies": [],
        }

    related_projects = await db.projects.find({"_id": {"$in": dependencies}}).to_list(length=500)
    related_map = {item["_id"]: item for item in related_projects}

    depends_on_info = []
    blocking_dependencies = []

    for dep_id in dependencies:
        dep_project = related_map.get(dep_id)
        if not dep_project:
            depends_on_info.append(
                {
                    "id": str(dep_id),
                    "name": "Unknown project",
                    "status": "missing",
                    "is_completed": False,
                }
            )
            blocking_dependencies.append(str(dep_id))
            continue

        dep_serialized = serialize_doc(dep_project)
        is_completed = dep_project.get("status") == ProjectStatus.COMPLETED.value
        depends_on_info.append(
            {
                "id": dep_serialized["id"],
                "name": dep_project.get("name", "Unnamed project"),
                "status": dep_project.get("status"),
                "is_completed": is_completed,
            }
        )
        if not is_completed:
            blocking_dependencies.append(dep_serialized["id"])

    return {
        "depends_on": depends_on_info,
        "is_blocked": len(blocking_dependencies) > 0,
        "blocking_dependencies": blocking_dependencies,
    }


def get_effective_project_status(project: dict, is_blocked: bool) -> str:
    if is_blocked:
        return ProjectStatus.BLOCKED.value

    base_status = project.get("status", ProjectStatus.NOT_STARTED.value)
    if base_status == ProjectStatus.COMPLETED.value:
        return ProjectStatus.COMPLETED.value

    due_date = project.get("due_date")
    if due_date:
        now = datetime.now(timezone.utc)
        if due_date.tzinfo is None:
            due_date = due_date.replace(tzinfo=timezone.utc)
        if due_date < now:
            return ProjectStatus.OVERDUE.value
        if due_date <= now + timedelta(days=3):
            return ProjectStatus.AT_RISK.value

    return base_status
