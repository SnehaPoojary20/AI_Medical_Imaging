"""Image decoding and preparation helpers."""

from io import BytesIO

from PIL import Image, ImageOps, UnidentifiedImageError


def load_image(content: bytes) -> Image.Image:
    """Load image bytes and return an RGB image."""
    try:
        with Image.open(BytesIO(content)) as image:
            image.load()

            # Correct orientation using image metadata, if present.
            image = ImageOps.exif_transpose(image)

            # 16-bit grayscale PNGs ("I;16") need scaling before conversion.
            if image.mode in ("I;16", "I"):
                image = image.point(lambda value: value / 256).convert("L")

            return image.convert("RGB")

    except (
        UnidentifiedImageError,
        OSError,
        Image.DecompressionBombError,
    ) as exc:
        raise ValueError(
            "Unable to load the image. Please provide a valid supported image."
        ) from exc


def center_crop_square(image: Image.Image) -> Image.Image:
    """Crop the longer side so the image becomes square (centered)."""
    width, height = image.size
    side = min(width, height)
    left = (width - side) // 2
    top = (height - side) // 2
    return image.crop((left, top, left + side, top + side))


def resize_image(image: Image.Image, size: tuple[int, int]) -> Image.Image:
    """Resize an image to (width, height)."""
    if size[0] <= 0 or size[1] <= 0:
        raise ValueError("Image dimensions must be positive.")

    return image.resize(size, Image.Resampling.LANCZOS)
