import sqlite3

from app import database


def _analyse(client, png_bytes):
    response = client.post(
        "/api/analysis", files={"file": ("scan.png", png_bytes, "image/png")}
    )
    assert response.status_code == 200
    return response.json()


def test_create_review_stores_model_output(client_with_model, png_bytes):
    study = _analyse(client_with_model, png_bytes)

    response = client_with_model.post(
        "/api/reviews",
        json={
            "study_id": study["study_id"],
            "decision": "approve",
            "notes": "  looks consistent  ",
            "reviewer": "Dr. Test",
        },
    )

    assert response.status_code == 201
    data = response.json()
    assert data["id"] >= 1
    assert data["decision"] == "approve"
    assert data["notes"] == "looks consistent"
    assert data["reviewer"] == "Dr. Test"
    assert data["model_prediction"] == study["prediction"]
    assert data["model_confidence"] == study["confidence"]
    assert data["created_at"]


def test_invalid_decision_rejected(client_with_model, png_bytes):
    study = _analyse(client_with_model, png_bytes)

    response = client_with_model.post(
        "/api/reviews", json={"study_id": study["study_id"], "decision": "maybe"}
    )

    assert response.status_code == 422


def test_unknown_study_returns_404(client):
    response = client.post(
        "/api/reviews", json={"study_id": "does-not-exist", "decision": "reject"}
    )

    assert response.status_code == 404


def test_blank_study_id_rejected(client):
    response = client.post(
        "/api/reviews", json={"study_id": "   ", "decision": "reject"}
    )

    assert response.status_code in (400, 404)


def test_notes_too_long_rejected(client_with_model, png_bytes):
    study = _analyse(client_with_model, png_bytes)

    response = client_with_model.post(
        "/api/reviews",
        json={
            "study_id": study["study_id"],
            "decision": "reject",
            "notes": "x" * 1001,
        },
    )

    assert response.status_code == 422


def test_review_history_and_filters(client_with_model, png_bytes):
    first = _analyse(client_with_model, png_bytes)
    second = _analyse(client_with_model, png_bytes)

    for study, decision in [(first, "approve"), (second, "reject"), (first, "reject")]:
        client_with_model.post(
            "/api/reviews",
            json={"study_id": study["study_id"], "decision": decision},
        )

    history = client_with_model.get("/api/reviews").json()
    assert len(history) == 3
    assert history[0]["id"] > history[-1]["id"]  # newest first

    limited = client_with_model.get("/api/reviews?limit=2").json()
    assert len(limited) == 2

    for_first = client_with_model.get(
        f"/api/reviews/study/{first['study_id']}"
    ).json()
    assert [item["decision"] for item in for_first] == ["reject", "approve"]


def test_get_review_by_id(client_with_model, png_bytes):
    study = _analyse(client_with_model, png_bytes)
    created = client_with_model.post(
        "/api/reviews", json={"study_id": study["study_id"], "decision": "approve"}
    ).json()

    found = client_with_model.get(f"/api/reviews/{created['id']}")

    assert found.status_code == 200
    assert found.json()["id"] == created["id"]
    assert client_with_model.get("/api/reviews/99999").status_code == 404
    assert client_with_model.get("/api/reviews/0").status_code == 400


def test_review_history_persists_across_restart(tmp_path, monkeypatch):
    """Records must survive the app (and its connections) being restarted."""
    monkeypatch.setattr(database, "DATABASE_PATH", tmp_path / "persist.db")

    database.init_db()
    database.create_study("study-1", "model", "finding", 0.5, None)
    database.create_review("study-1", "approve", notes="kept")

    # "Restart": initialise again against the same file.
    database.init_db()

    reviews = database.get_reviews_for_study("study-1")
    assert len(reviews) == 1
    assert reviews[0]["notes"] == "kept"


def test_sql_injection_is_treated_as_data(client):
    response = client.post(
        "/api/reviews",
        json={"study_id": "x'; DROP TABLE reviews; --", "decision": "approve"},
    )

    assert response.status_code == 404  # unknown study, tables untouched
    assert client.get("/api/reviews").status_code == 200


def test_old_database_is_upgraded(tmp_path, monkeypatch):
    """A database created by the first version gains the new columns."""
    path = tmp_path / "old.db"
    connection = sqlite3.connect(path)
    connection.execute(
        """
        CREATE TABLE reviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            study_id TEXT NOT NULL,
            decision TEXT NOT NULL,
            notes TEXT,
            created_at TEXT NOT NULL
        )
        """
    )
    connection.execute(
        "INSERT INTO reviews (study_id, decision, notes, created_at) "
        "VALUES ('old', 'approve', NULL, '2026-01-01T00:00:00+00:00')"
    )
    connection.commit()
    connection.close()

    monkeypatch.setattr(database, "DATABASE_PATH", path)
    database.init_db()

    reviews = database.get_reviews_for_study("old")
    assert len(reviews) == 1
    assert reviews[0]["reviewer"] is None
