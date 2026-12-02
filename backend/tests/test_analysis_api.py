from app.ml.model_loader import ModelUnavailableError
from tests.conftest import make_png


def test_successful_upload(client_with_model, png_bytes):
    response = client_with_model.post(
        "/api/analysis", files={"file": ("scan.png", png_bytes, "image/png")}
    )

    assert response.status_code == 200
    data = response.json()
    assert data["study_id"]
    assert data["prediction"].startswith("finding_")
    assert 0.0 <= data["confidence"] <= 1.0
    assert len(data["findings"]) == 5
    assert data["heatmap_url"].startswith("/api/analysis/heatmaps/")
    assert "not for clinical use" in data["disclaimer"]


def test_heatmap_can_be_downloaded(client_with_model, png_bytes):
    analysis = client_with_model.post(
        "/api/analysis", files={"file": ("scan.png", png_bytes, "image/png")}
    ).json()

    heatmap = client_with_model.get(analysis["heatmap_url"])

    assert heatmap.status_code == 200
    assert heatmap.headers["content-type"] == "image/png"
    assert heatmap.content.startswith(b"\x89PNG")


def test_same_image_gives_same_prediction(client_with_model, png_bytes):
    files = {"file": ("scan.png", png_bytes, "image/png")}

    first = client_with_model.post("/api/analysis", files=files).json()
    second = client_with_model.post("/api/analysis", files=files).json()

    assert first["prediction"] == second["prediction"]
    assert first["findings"] == second["findings"]
    assert first["study_id"] != second["study_id"]


def test_invalid_extension_rejected(client_with_model, png_bytes):
    response = client_with_model.post(
        "/api/analysis", files={"file": ("scan.pdf", png_bytes, "application/pdf")}
    )

    assert response.status_code == 400
    assert "extension" in response.json()["detail"].lower()


def test_corrupted_image_rejected(client_with_model):
    response = client_with_model.post(
        "/api/analysis", files={"file": ("scan.png", b"not an image", "image/png")}
    )

    assert response.status_code == 400


def test_empty_file_rejected(client_with_model):
    response = client_with_model.post(
        "/api/analysis", files={"file": ("scan.png", b"", "image/png")}
    )

    assert response.status_code == 400


def test_missing_upload_rejected(client_with_model):
    response = client_with_model.post("/api/analysis")

    assert response.status_code == 422


def test_oversized_upload_rejected(client_with_model, png_bytes, monkeypatch):
    monkeypatch.setattr("app.api.analysis.MAX_UPLOAD_SIZE_BYTES", 100)

    response = client_with_model.post(
        "/api/analysis", files={"file": ("scan.png", png_bytes, "image/png")}
    )

    assert response.status_code == 413


def test_model_unavailable_returns_503(client, png_bytes, monkeypatch):
    def fail():
        raise ModelUnavailableError("weights could not be downloaded")

    monkeypatch.setattr("app.services.analysis_service.get_model", fail)

    response = client.post(
        "/api/analysis", files={"file": ("scan.png", png_bytes, "image/png")}
    )

    assert response.status_code == 503
    assert "weights" in response.json()["detail"]


def test_unexpected_failure_returns_500_without_details(
    client, png_bytes, monkeypatch
):
    def boom():
        raise RuntimeError("secret internal detail")

    monkeypatch.setattr("app.services.analysis_service.get_model", boom)

    response = client.post(
        "/api/analysis", files={"file": ("scan.png", png_bytes, "image/png")}
    )

    assert response.status_code == 500
    assert "secret" not in response.text


def test_heatmap_path_traversal_blocked(client):
    for name in ["../secret.png", "..%2Fsecret.png", "notahash.png", "a.txt"]:
        response = client.get(f"/api/analysis/heatmaps/{name}")
        assert response.status_code in (400, 404)


def test_unknown_heatmap_is_404(client):
    response = client.get(f"/api/analysis/heatmaps/{'0' * 32}.png")

    assert response.status_code == 404


def test_rgb_jpeg_is_accepted(client_with_model):
    import io

    from PIL import Image

    buffer = io.BytesIO()
    Image.open(io.BytesIO(make_png(mode="RGB"))).save(buffer, format="JPEG")

    response = client_with_model.post(
        "/api/analysis", files={"file": ("scan.jpg", buffer.getvalue(), "image/jpeg")}
    )

    assert response.status_code == 200
