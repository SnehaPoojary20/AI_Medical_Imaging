"""Business logic for the review workflow and audit trail."""

from app import database


class StudyNotFoundError(LookupError):
    """Raised when a review refers to a study that was never analysed."""


def submit_review(
    study_id: str,
    decision: str,
    notes: str | None = None,
    reviewer: str | None = None,
) -> dict:
    """Save an approve/reject review for an analysed study.

    The model output for the study is copied into the review record so the
    audit trail shows exactly what the reviewer was looking at.
    """
    study_id = study_id.strip()
    if not study_id:
        raise ValueError("Study ID cannot be empty.")

    if decision not in {"approve", "reject"}:
        raise ValueError("Decision must be 'approve' or 'reject'.")

    if notes is not None:
        notes = notes.strip() or None
    if reviewer is not None:
        reviewer = reviewer.strip() or None

    study = database.get_study(study_id)
    if study is None:
        raise StudyNotFoundError("No analysed study exists with that ID.")

    return database.create_review(
        study_id=study_id,
        decision=decision,
        notes=notes,
        reviewer=reviewer,
        model_name=study["model_name"],
        model_prediction=study["prediction"],
        model_confidence=study["confidence"],
    )


def fetch_review(review_id: int) -> dict | None:
    """Get one review using its database ID."""
    if review_id <= 0:
        raise ValueError("Review ID must be positive.")
    return database.get_review(review_id)


def fetch_study_reviews(study_id: str) -> list[dict]:
    """Get all reviews associated with a study."""
    study_id = study_id.strip()
    if not study_id:
        raise ValueError("Study ID cannot be empty.")
    return database.get_reviews_for_study(study_id)


def fetch_review_history(limit: int = 50, offset: int = 0) -> list[dict]:
    """Get the most recent reviews."""
    return database.list_reviews(limit=limit, offset=offset)
