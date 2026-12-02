from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.config import DISCLAIMER


class HealthResponse(BaseModel):
    """API health-check response."""

    status: str
    app_name: str
    version: str


class Finding(BaseModel):
    """One model output label and its (uncalibrated) score."""

    label: str
    score: float = Field(ge=0.0, le=1.0)


class AnalysisResponse(BaseModel):
    """Model output for one analysed image."""

    study_id: str
    model_name: str
    prediction: str
    confidence: float = Field(ge=0.0, le=1.0)
    findings: list[Finding] = []
    heatmap_url: str | None = None
    disclaimer: str = DISCLAIMER


class ReviewCreate(BaseModel):
    """Request body for recording a review decision."""

    study_id: str = Field(min_length=1, max_length=100)
    decision: Literal["approve", "reject"]
    notes: str | None = Field(default=None, max_length=1000)
    reviewer: str | None = Field(default=None, max_length=100)


class ReviewResponse(BaseModel):
    """A saved review record (audit-trail entry)."""

    id: int
    study_id: str
    decision: Literal["approve", "reject"]
    notes: str | None = None
    reviewer: str | None = None
    model_name: str | None = None
    model_prediction: str | None = None
    model_confidence: float | None = None
    created_at: datetime
