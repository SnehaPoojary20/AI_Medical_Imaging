import io

import pytest
import torch
from fastapi.testclient import TestClient
from PIL import Image
from torch import nn
from torchvision import models

from app import database
from app.main import app

NUM_LABELS = 18
LABELS = [f"finding_{i}" for i in range(NUM_LABELS)]


@pytest.fixture(scope="session")
def tiny_model():
    """A real DenseNet-121 with random weights, shaped like the xrv model."""
    torch.manual_seed(0)
    model = models.densenet121(weights=None)
    model.features.conv0 = nn.Conv2d(
        1, 64, kernel_size=7, stride=2, padding=3, bias=False
    )
    model.classifier = nn.Linear(model.classifier.in_features, NUM_LABELS)
    model.pathologies = LABELS
    model.eval()
    return model


@pytest.fixture
def client(tmp_path, monkeypatch):
    """Test client with an isolated SQLite database and output folder."""
    monkeypatch.setattr(database, "DATABASE_PATH", tmp_path / "test.db")

    outputs = tmp_path / "outputs"
    monkeypatch.setattr("app.services.analysis_service.OUTPUT_DIR", outputs)
    monkeypatch.setattr("app.api.analysis.OUTPUT_DIR", outputs)

    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def client_with_model(client, tiny_model, monkeypatch):
    """Client whose analysis endpoint uses the lightweight test model."""
    monkeypatch.setattr(
        "app.services.analysis_service.get_model", lambda: tiny_model
    )
    return client


def make_png(width=300, height=240, mode="L") -> bytes:
    """Create a small synthetic image (gradient + a bright blob)."""
    image = Image.new(mode, (width, height))
    pixels = image.load()
    for x in range(width):
        for y in range(height):
            value = int(255 * x / max(width - 1, 1))
            if (x - width // 2) ** 2 + (y - height // 2) ** 2 < 40**2:
                value = 255
            pixels[x, y] = value if mode == "L" else (value, value, value)

    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


@pytest.fixture
def png_bytes() -> bytes:
    return make_png()
