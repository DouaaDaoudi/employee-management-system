from pydantic import BaseModel, Field


class BudgetBase(BaseModel):
    project_id: str
    amount: float = Field(ge=0)
    spent: float = Field(ge=0)
    category: str


class BudgetCreate(BudgetBase):
    pass


class BudgetUpdate(BaseModel):
    amount: float | None = Field(default=None, ge=0)
    spent: float | None = Field(default=None, ge=0)
    category: str | None = None


class BudgetOut(BudgetBase):
    id: str
