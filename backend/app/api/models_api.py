from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session, joinedload

from backend.app.core.errors import AppError
from backend.app.core.security import get_bearer_payload
from backend.app.database.session import get_db
from backend.app.models.entities import ModelRegistry
from backend.app.schemas.models import ModelRegistryItem, ModelsListResponse

router = APIRouter(tags=["models"])


@router.get("/models", response_model=ModelsListResponse)
def list_models(
    _: dict = Depends(get_bearer_payload),
    db: Session = Depends(get_db),
):
    items = (
        db.query(ModelRegistry)
        .options(joinedload(ModelRegistry.card))
        .order_by(ModelRegistry.task, ModelRegistry.id)
        .all()
    )
    return ModelsListResponse(
        models=[ModelRegistryItem.model_validate(m) for m in items]
    )


@router.get("/models/{model_id}", response_model=ModelRegistryItem)
def get_model(
    model_id: str,
    _: dict = Depends(get_bearer_payload),
    db: Session = Depends(get_db),
):
    model = (
        db.query(ModelRegistry)
        .options(joinedload(ModelRegistry.card))
        .filter(ModelRegistry.id == model_id)
        .first()
    )
    if not model:
        raise AppError(code="MODEL_NOT_FOUND", message=f"Model '{model_id}' not found.", status_code=404)
    return ModelRegistryItem.model_validate(model)
