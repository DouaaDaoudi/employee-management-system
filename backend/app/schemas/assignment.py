from pydantic import BaseModel


class AssignmentBase(BaseModel):
    user_id: str
    project_id: str
    task_id: str | None = None
    role: str


class AssignmentCreate(AssignmentBase):
    pass


class AssignmentOut(AssignmentBase):
    id: str
