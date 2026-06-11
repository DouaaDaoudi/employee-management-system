from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class ProjectStatus(str, Enum):
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    BLOCKED = "blocked"
    AT_RISK = "at_risk"
    OVERDUE = "overdue"


class ProjectBase(BaseModel):
    name: str
    description: str = ""
    status: ProjectStatus = ProjectStatus.NOT_STARTED
    progress: int = Field(default=0, ge=0, le=100)
    start_date: datetime | None = None
    due_date: datetime | None = None
    depends_on: list[str] = Field(default_factory=list)
    assigned_manager_id: str | None = None


class ProjectCreate(ProjectBase):
    assigned_employee_ids: list[str] = Field(default_factory=list)
    budget_amount: float | None = Field(default=None, ge=0)


class ProjectUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    status: ProjectStatus | None = None
    progress: int | None = Field(default=None, ge=0, le=100)
    start_date: datetime | None = None
    due_date: datetime | None = None
    depends_on: list[str] | None = None
    assigned_manager_id: str | None = None
    assigned_employee_ids: list[str] | None = None
    budget_amount: float | None = Field(default=None, ge=0)


class ProjectOut(ProjectBase):
    id: str
    created_by: str
    created_at: datetime
    is_blocked: bool = False
    blocking_dependencies: list[str] = Field(default_factory=list)
    budget_total: float = 0
    budget_spent: float = 0
    budget_spent_percentage: float = 0
    assigned_manager_name: str | None = None
    assigned_employee_ids: list[str] = Field(default_factory=list)
    assigned_employee_names: list[str] = Field(default_factory=list)
