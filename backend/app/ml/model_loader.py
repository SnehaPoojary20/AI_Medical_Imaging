"""Loading of the pretrained chest X-ray model.

The model is the DenseNet-121 from the TorchXRayVision project
(https://github.com/mlmed/torchxrayvision). It is a *research* model trained
on several public chest X-ray datasets and outputs 18 independent
(multi-label) pathology scores. The weights are downloaded automatically the
first time the model is loaded and cached in ``~/.torchxrayvision``.
"""

import logging
import threading

import torch
import torch.nn.functional as F
from torch import nn

from app.config import XRV_WEIGHTS

logger = logging.getLogger(__name__)

MODEL_NAME = f"TorchXRayVision DenseNet-121 ({XRV_WEIGHTS})"
IMAGE_SIZE = 224
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")


class ModelUnavailableError(RuntimeError):
    """Raised when the pretrained model cannot be loaded."""


_model: nn.Module | None = None
_lock = threading.Lock()


def load_model() -> nn.Module:
    """Download (if needed) and load the pretrained model."""
    try:
        import torchxrayvision as xrv

        model = xrv.models.DenseNet(weights=XRV_WEIGHTS)
    except Exception as exc:  # network failure, missing package, bad name...
        logger.exception("Could not load pretrained model")
        raise ModelUnavailableError(
            "The pretrained model could not be loaded. Check that "
            "'torchxrayvision' is installed and that the weights can be "
            "downloaded (internet access to github.com is needed once)."
        ) from exc

    model.to(DEVICE)
    model.eval()
    return model


def get_model() -> nn.Module:
    """Return the shared model, loading it on first use (thread-safe)."""
    global _model

    if _model is None:
        with _lock:
            if _model is None:
                _model = load_model()
    return _model


def is_model_loaded() -> bool:
    """Whether the model has already been loaded into memory."""
    return _model is not None


def forward_logits(model: nn.Module, tensor: torch.Tensor) -> torch.Tensor:
    """Run the network and return raw logits (before the sigmoid).

    TorchXRayVision's own ``forward`` applies a sigmoid and threshold
    normalisation. Grad-CAM needs the raw logit of one class, so the same
    layers are applied here without those post-processing steps.
    """
    features = model.features(tensor)
    pooled = F.adaptive_avg_pool2d(torch.relu(features), (1, 1)).flatten(1)
    return model.classifier(pooled)
