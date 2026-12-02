"""SQLite persistence for studies and the review audit trail."""

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

from app.config import DATABASE_PATH


def get_connection() -> sqlite3.Connection:
    """Create and return a database connection."""
    database_path = Path(DATABASE_PATH)
    database_path.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(str(database_path), timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


@contextmanager
def get_db() -> Iterator[sqlite3.Connection]:
    """Provide a database connection and manage the transaction."""
    connection = get_connection()
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


# Columns added after the first version of the reviews table.
_REVIEW_EXTRA_COLUMNS = {
    "reviewer": "TEXT",
    "model_name": "TEXT",
    "model_prediction": "TEXT",
    "model_confidence": "REAL",
}


def init_db() -> None:
    """Create tables if needed and upgrade older databases in place."""
    with get_db() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS studies (
                study_id TEXT PRIMARY KEY
                    CHECK(length(study_id) BETWEEN 1 AND 100),
                model_name TEXT NOT NULL,
                prediction TEXT NOT NULL,
                confidence REAL NOT NULL,
                heatmap_url TEXT,
                created_at TEXT NOT NULL
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS reviews (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                study_id TEXT NOT NULL
                    CHECK(length(study_id) BETWEEN 1 AND 100),
                decision TEXT NOT NULL
                    CHECK(decision IN ('approve', 'reject')),
                notes TEXT
                    CHECK(notes IS NULL OR length(notes) <= 1000),
                reviewer TEXT,
                model_name TEXT,
                model_prediction TEXT,
                model_confidence REAL,
                created_at TEXT NOT NULL
            )
            """
        )

        # Upgrade a database created by an earlier version.
        existing = {
            row["name"]
            for row in connection.execute("PRAGMA table_info(reviews)")
        }
        for column, column_type in _REVIEW_EXTRA_COLUMNS.items():
            if column not in existing:
                connection.execute(
                    f"ALTER TABLE reviews ADD COLUMN {column} {column_type}"
                )

        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_reviews_study_id "
            "ON reviews(study_id)"
        )


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


# ---------------------------------------------------------------- studies
def create_study(
    study_id: str,
    model_name: str,
    prediction: str,
    confidence: float,
    heatmap_url: str | None,
) -> dict:
    """Save the model output for an analysed study."""
    with get_db() as connection:
        connection.execute(
            """
            INSERT INTO studies (
                study_id, model_name, prediction, confidence,
                heatmap_url, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (study_id, model_name, prediction, confidence, heatmap_url, _now()),
        )
        row = connection.execute(
            "SELECT * FROM studies WHERE study_id = ?", (study_id,)
        ).fetchone()
        return dict(row)


def get_study(study_id: str) -> dict | None:
    """Retrieve a study by its identifier."""
    with get_db() as connection:
        row = connection.execute(
            "SELECT * FROM studies WHERE study_id = ?", (study_id,)
        ).fetchone()
        return dict(row) if row is not None else None


# ---------------------------------------------------------------- reviews
def create_review(
    study_id: str,
    decision: str,
    notes: str | None = None,
    reviewer: str | None = None,
    model_name: str | None = None,
    model_prediction: str | None = None,
    model_confidence: float | None = None,
) -> dict:
    """Save a review and return the created record."""
    with get_db() as connection:
        cursor = connection.execute(
            """
            INSERT INTO reviews (
                study_id, decision, notes, reviewer,
                model_name, model_prediction, model_confidence, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                study_id,
                decision,
                notes,
                reviewer,
                model_name,
                model_prediction,
                model_confidence,
                _now(),
            ),
        )
        row = connection.execute(
            "SELECT * FROM reviews WHERE id = ?", (cursor.lastrowid,)
        ).fetchone()
        return dict(row)


def get_review(review_id: int) -> dict | None:
    """Retrieve a review by its database ID."""
    with get_db() as connection:
        row = connection.execute(
            "SELECT * FROM reviews WHERE id = ?", (review_id,)
        ).fetchone()
        return dict(row) if row is not None else None


def get_reviews_for_study(study_id: str) -> list[dict]:
    """Retrieve all reviews associated with a study, newest first."""
    with get_db() as connection:
        rows = connection.execute(
            "SELECT * FROM reviews WHERE study_id = ? ORDER BY id DESC",
            (study_id,),
        ).fetchall()
        return [dict(row) for row in rows]


def list_reviews(limit: int = 50, offset: int = 0) -> list[dict]:
    """Retrieve review history, newest first."""
    with get_db() as connection:
        rows = connection.execute(
            "SELECT * FROM reviews ORDER BY id DESC LIMIT ? OFFSET ?",
            (limit, offset),
        ).fetchall()
        return [dict(row) for row in rows]
