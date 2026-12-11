from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel


class ModelCardOut(BaseModel):
    training_summary: str
    evaluation: str
    limitations: str
    intended_use: str
    prohibited_use: str
    dataset_info: str = ""
    hardware_info: str = ""
    preprocessing: str = ""
    change_history: str = ""
    updated_at: datetime

    model_config = {"from_attributes": True}


class ModelRegistryItem(BaseModel):
    id: str
    model_key: str
    version: str
    task: str
    licence: str
    cost: str
    latency: str
    p95_latency_ms: float
    dimensions: Optional[int] = None
    fallback: Optional[str] = None
    owner: str
    active: bool
    card: Optional[ModelCardOut] = None

    model_config = {"from_attributes": True}


class ModelsListResponse(BaseModel):
    models: List[ModelRegistryItem]
