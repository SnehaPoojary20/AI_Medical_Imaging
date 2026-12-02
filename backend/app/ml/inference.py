"""Image preprocessing and model inference."""

import numpy as np
import torch
from PIL import Image

from app.ml.model_loader import (
    DEVICE,
    IMAGE_SIZE,
    MODEL_NAME,
    forward_logits,
    get_model,  # re-exported so callers (and tests) can patch it here
)
from app.utils.image_processing import (
    center_crop_square,
    load_image,
    resize_image,
)

# Largest side (pixels) of the image shown under the Grad-CAM overlay.
DISPLAY_SIZE = 512

TOP_FINDINGS = 5

__all__ = ["get_model", "prepare_tensor", "predict_image", "predict_tensor"]


def prepare_tensor(content: bytes) -> tuple[Image.Image, torch.Tensor]:
    """Decode an image and convert it into a model input tensor.

    Returns ``(display_image, tensor)``. ``display_image`` is the square,
    centre-cropped RGB image the model actually sees (shown under the
    heatmap); ``tensor`` has shape [1, 1, 224, 224] and is scaled to the
    [-1024, 1024] range expected by TorchXRayVision models.
    """
    image = center_crop_square(load_image(content))

    display = image
    if display.width > DISPLAY_SIZE:
        display = resize_image(display, (DISPLAY_SIZE, DISPLAY_SIZE))

    gray = resize_image(image.convert("L"), (IMAGE_SIZE, IMAGE_SIZE))
    pixels = np.asarray(gray, dtype=np.float32)
    pixels = (2.0 * (pixels / 255.0) - 1.0) * 1024.0

    tensor = torch.from_numpy(pixels).unsqueeze(0).unsqueeze(0)
    return display, tensor.to(DEVICE)


def predict_tensor(model: torch.nn.Module, tensor: torch.Tensor) -> dict:
    """Run inference on a prepared tensor."""
    labels = list(getattr(model, "pathologies", []))

    with torch.inference_mode():
        logits = forward_logits(model, tensor)
        scores = torch.sigmoid(logits)[0]

    if len(labels) != scores.numel():
        raise RuntimeError(
            "The model's label list does not match its output size."
        )

    probabilities = {
        label: float(scores[index].item())
        for index, label in enumerate(labels)
    }
    class_index = int(torch.argmax(scores).item())
    ranked = sorted(probabilities.items(), key=lambda item: item[1], reverse=True)

    return {
        "model_name": MODEL_NAME,
        "prediction": labels[class_index],
        "class_index": class_index,
        "confidence": probabilities[labels[class_index]],
        "probabilities": probabilities,
        "findings": [
            {"label": label, "score": score}
            for label, score in ranked[:TOP_FINDINGS]
        ],
    }


def predict_image(content: bytes) -> dict:
    """Run inference and return the highest-scoring output label."""
    model = get_model()
    _, tensor = prepare_tensor(content)
    return predict_tensor(model, tensor)
