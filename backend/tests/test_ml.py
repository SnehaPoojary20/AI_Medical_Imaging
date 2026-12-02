import numpy as np
import torch

from app.ml.gradcam import compute_gradcam, generate_gradcam
from app.ml.inference import predict_image, predict_tensor, prepare_tensor
from tests.conftest import LABELS, make_png


def test_prepare_tensor_shape_and_range():
    display, tensor = prepare_tensor(make_png(300, 240))

    assert tensor.shape == (1, 1, 224, 224)
    assert tensor.min() >= -1024 and tensor.max() <= 1024
    # The model sees a centred square crop of the 300x240 image.
    assert display.size == (240, 240)
    assert display.mode == "RGB"


def test_prediction_returns_valid_output(tiny_model):
    _, tensor = prepare_tensor(make_png())
    result = predict_tensor(tiny_model, tensor)

    assert result["prediction"] in LABELS
    assert result["class_index"] == LABELS.index(result["prediction"])
    assert 0.0 <= result["confidence"] <= 1.0
    assert len(result["probabilities"]) == len(LABELS)
    assert len(result["findings"]) == 5
    scores = [item["score"] for item in result["findings"]]
    assert scores == sorted(scores, reverse=True)
    assert result["findings"][0]["label"] == result["prediction"]


def test_predict_image_uses_loaded_model(tiny_model, monkeypatch):
    monkeypatch.setattr("app.ml.inference.get_model", lambda: tiny_model)

    result = predict_image(make_png())

    assert result["prediction"] in LABELS


def test_prediction_is_reproducible(tiny_model):
    _, tensor = prepare_tensor(make_png())

    first = predict_tensor(tiny_model, tensor)
    second = predict_tensor(tiny_model, tensor)

    assert first["probabilities"] == second["probabilities"]


def test_gradcam_map_is_normalised(tiny_model):
    _, tensor = prepare_tensor(make_png())

    cam = compute_gradcam(tiny_model, tensor, target_class=3)

    assert cam.shape == (7, 7)
    assert 0.0 <= cam.min() and cam.max() <= 1.0


def test_gradcam_overlay_matches_displayed_image(tiny_model):
    display, tensor = prepare_tensor(make_png(300, 240))

    overlay = generate_gradcam(tiny_model, tensor, display)

    assert overlay.size == display.size
    assert overlay.mode == "RGB"


def test_gradcam_is_reproducible(tiny_model):
    display, tensor = prepare_tensor(make_png())

    first = np.asarray(generate_gradcam(tiny_model, tensor, display))
    second = np.asarray(generate_gradcam(tiny_model, tensor, display))

    assert np.array_equal(first, second)


def test_gradcam_rejects_bad_input(tiny_model):
    bad = torch.zeros((2, 1, 224, 224))

    try:
        compute_gradcam(tiny_model, bad)
    except ValueError:
        pass
    else:
        raise AssertionError("expected ValueError for a batch of two images")


def test_gradcam_rejects_bad_class(tiny_model):
    _, tensor = prepare_tensor(make_png())

    try:
        compute_gradcam(tiny_model, tensor, target_class=999)
    except ValueError:
        pass
    else:
        raise AssertionError("expected ValueError for an invalid class index")


def test_gradcam_leaves_no_hooks_behind(tiny_model):
    _, tensor = prepare_tensor(make_png())

    compute_gradcam(tiny_model, tensor)

    assert len(tiny_model.features.denseblock4._forward_hooks) == 0
