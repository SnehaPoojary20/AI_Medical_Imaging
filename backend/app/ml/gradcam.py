"""Grad-CAM explanations for the DenseNet-121 model."""

import numpy as np
import torch
from PIL import Image

from app.ml.model_loader import DEVICE, forward_logits


def _jet_colormap(values: np.ndarray) -> np.ndarray:
    """Map values in [0, 1] to an RGB 'jet'-style colour array (uint8)."""
    red = np.clip(1.5 - np.abs(4.0 * values - 3.0), 0.0, 1.0)
    green = np.clip(1.5 - np.abs(4.0 * values - 2.0), 0.0, 1.0)
    blue = np.clip(1.5 - np.abs(4.0 * values - 1.0), 0.0, 1.0)
    return (np.stack([red, green, blue], axis=-1) * 255).astype(np.uint8)


def compute_gradcam(
    model: torch.nn.Module,
    input_tensor: torch.Tensor,
    target_class: int | None = None,
) -> np.ndarray:
    """Return a Grad-CAM map for one class, normalised to [0, 1].

    The map has the spatial size of the last DenseNet feature block
    (7x7 for a 224x224 input).
    """
    if input_tensor.ndim != 4 or input_tensor.shape[0] != 1:
        raise ValueError(
            "Grad-CAM expects one image with tensor shape [1, C, H, W]."
        )

    target_layer = model.features.denseblock4
    captured: dict[str, torch.Tensor] = {}

    def save_activations(module, inputs, output):
        captured["features"] = output
        output.retain_grad()

    hook = target_layer.register_forward_hook(save_activations)

    try:
        model.eval()
        model.zero_grad(set_to_none=True)

        # Gradients are required, so do not use inference_mode here.
        with torch.enable_grad():
            tensor = input_tensor.to(DEVICE).clone().requires_grad_(False)
            logits = forward_logits(model, tensor)

            if target_class is None:
                target_class = int(logits.argmax(dim=1).item())

            if not 0 <= target_class < logits.shape[1]:
                raise ValueError("target_class is outside the model output range.")

            logits[0, target_class].backward()

            feature_maps = captured["features"]
            gradients = feature_maps.grad

            if gradients is None:
                raise RuntimeError("Could not calculate Grad-CAM gradients.")

            # Channel weights = average gradient over the spatial dimensions.
            weights = gradients.mean(dim=(2, 3), keepdim=True)
            cam = torch.relu((weights * feature_maps).sum(dim=1))[0]
            cam = cam.detach().cpu().numpy()

        minimum, maximum = float(cam.min()), float(cam.max())
        if maximum > minimum:
            cam = (cam - minimum) / (maximum - minimum)
        else:
            cam = np.zeros_like(cam)

        return cam

    finally:
        hook.remove()
        model.zero_grad(set_to_none=True)


def generate_gradcam(
    model: torch.nn.Module,
    input_tensor: torch.Tensor,
    original_image: Image.Image,
    target_class: int | None = None,
    overlay_alpha: float = 0.4,
) -> Image.Image:
    """Generate a Grad-CAM heatmap overlaid on ``original_image``.

    Args:
        model: The loaded DenseNet-121 model.
        input_tensor: Preprocessed image with shape [1, C, H, W].
        original_image: RGB image shown beneath the heatmap. It must show the
            same region of the scan that the model received.
        target_class: Output class to explain. Defaults to the top score.
        overlay_alpha: Heatmap opacity, between 0 and 1.

    Returns:
        An RGB PIL image with the heatmap blended over the original image.
    """
    if not 0.0 <= overlay_alpha <= 1.0:
        raise ValueError("overlay_alpha must be between 0 and 1.")

    cam = compute_gradcam(model, input_tensor, target_class)

    # Smoothly upscale the low-resolution map to the displayed image size.
    cam_image = Image.fromarray((cam * 255).astype(np.uint8)).resize(
        original_image.size, Image.Resampling.BICUBIC
    )
    cam_resized = np.asarray(cam_image, dtype=np.float32) / 255.0

    heatmap = Image.fromarray(_jet_colormap(cam_resized))
    base = original_image.convert("RGB")

    return Image.blend(base, heatmap, overlay_alpha)
