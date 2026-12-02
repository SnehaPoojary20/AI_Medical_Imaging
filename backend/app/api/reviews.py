from fastapi import APIRouter, HTTPException, Query

from app.schemas import ReviewCreate, ReviewResponse
from app.services.review_service import (
    StudyNotFoundError,
    fetch_review,
    fetch_review_history,
    fetch_study_reviews,
    submit_review,
)

router = APIRouter(prefix="/api/reviews", tags=["Reviews"])


@router.post("", response_model=ReviewResponse, status_code=201)
def create_review_endpoint(payload: ReviewCreate):
    """Save a review for an analysed study."""
    try:
        result = submit_review(
            study_id=payload.study_id,
            decision=payload.decision,
            notes=payload.notes,
            reviewer=payload.reviewer,
        )
        return ReviewResponse(**result)

    except StudyNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("", response_model=list[ReviewResponse])
def list_reviews_endpoint(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
):
    """Retrieve review history, newest first."""
    return [
        ReviewResponse(**item)
        for item in fetch_review_history(limit=limit, offset=offset)
    ]


@router.get("/study/{study_id}", response_model=list[ReviewResponse])
def get_study_reviews_endpoint(study_id: str):
    """Retrieve reviews associated with a study."""
    try:
        return [ReviewResponse(**item) for item in fetch_study_reviews(study_id)]
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/{review_id}", response_model=ReviewResponse)
def get_review_endpoint(review_id: int):
    """Retrieve one review by its ID."""
    try:
        result = fetch_review(review_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if result is None:
        raise HTTPException(status_code=404, detail="Review not found.")

    return ReviewResponse(**result)
