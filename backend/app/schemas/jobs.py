from datetime import datetime
from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class JobCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=255)
    description: str = Field(..., min_length=10)
    status: Literal["draft", "active", "archived"] = "draft"


class JobUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=2, max_length=255)
    description: Optional[str] = Field(None, min_length=10)
    status: Optional[Literal["draft", "active", "archived"]] = None


class JobRequirementIn(BaseModel):
    criterion: str = Field(..., min_length=1, max_length=255)
    normalized_value: Optional[str] = None
    type: Literal["skill", "experience", "education", "other"] = "skill"
    importance: Literal["must_have", "preferred"] = "must_have"
    source_span: Optional[str] = None


class JobRequirementOut(BaseModel):
    id: str
    job_id: str
    criterion: str
    normalized_value: Optional[str] = None
    type: str
    importance: str
    source_span: Optional[str] = None
    confirmed_by: Optional[str] = None
    confirmed_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class ConfirmRequirementsRequest(BaseModel):
    requirements: List[JobRequirementIn] = Field(..., min_length=1)


class JobOut(BaseModel):
    id: str
    recruiter_id: str
    title: str
    description: str
    status: str
    version: int
    requirements_confirmed: bool
    created_at: datetime
    updated_at: datetime
    requirements: List[JobRequirementOut] = []
    resume_count: int = 0
    last_run_id: Optional[str] = None

    model_config = {"from_attributes": True}
