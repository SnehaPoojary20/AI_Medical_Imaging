def test_root_endpoint(client):
    response = client.get("/")

    assert response.status_code == 200
    data = response.json()
    assert "message" in data
    assert data["docs"] == "/docs"


def test_health_endpoint(client):
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_health_response_is_json(client):
    response = client.get("/api/health")

    assert response.headers["content-type"].startswith("application/json")


def test_model_status_does_not_load_model(client):
    response = client.get("/api/health/model-status")

    assert response.status_code == 200
    data = response.json()
    assert "model_name" in data
    assert data["weights"]
    assert isinstance(data["loaded"], bool)


def test_cors_allows_frontend_origin(client):
    response = client.options(
        "/api/analysis",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
        },
    )

    assert response.status_code == 200
    assert (
        response.headers["access-control-allow-origin"]
        == "http://localhost:5173"
    )
