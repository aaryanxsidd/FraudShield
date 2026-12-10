import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class FeatureImportanceItem(BaseModel):
    feature: str
    importance: float


class PRCurvePoint(BaseModel):
    recall: float
    precision: float


class ConfusionMatrixOut(BaseModel):
    tn: int
    fp: int
    fn: int
    tp: int


class ModelVersionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    version: str
    algorithm_summary: str
    is_active: bool
    metrics: dict
    feature_importances: list[dict]
    training_samples: int
    data_source_note: str
    trained_at: datetime


class MLMetricsResponse(BaseModel):
    active_model: ModelVersionOut
    disclaimer: str
