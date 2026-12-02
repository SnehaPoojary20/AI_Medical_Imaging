import io

import pytest
from PIL import Image

from app.utils.image_processing import center_crop_square, load_image
from app.utils.validators import (
    validate_image_content,
    validate_image_extension,
    validate_image_size,
    validate_image_upload,
)
from tests.conftest import make_png


@pytest.mark.parametrize("name", ["scan.png", "scan.jpg", "scan.jpeg", "SCAN.PNG"])
def test_valid_extensions(name):
    validate_image_extension(name)  # must not raise


@pytest.mark.parametrize("name", ["document.pdf", "scan.dcm", "scan", "scan.gif"])
def test_invalid_extensions(name):
    with pytest.raises(ValueError):
        validate_image_extension(name)


def test_empty_file_rejected():
    with pytest.raises(ValueError, match="empty"):
        validate_image_size(b"")


def test_corrupted_image_rejected():
    with pytest.raises(ValueError, match="not a valid"):
        validate_image_content(b"this is definitely not an image")


def test_truncated_png_rejected():
    with pytest.raises(ValueError):
        validate_image_upload("scan.png", make_png()[:60])


def test_valid_upload_passes():
    validate_image_upload("scan.png", make_png())


def test_load_image_returns_rgb():
    image = load_image(make_png(mode="L"))
    assert image.mode == "RGB"


def test_load_image_handles_16_bit_grayscale():
    image = Image.new("I;16", (32, 32), 40000)
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")

    loaded = load_image(buffer.getvalue())

    assert loaded.mode == "RGB"
    assert loaded.getpixel((0, 0))[0] > 100  # scaled, not clipped to white or black


def test_center_crop_is_square():
    cropped = center_crop_square(Image.new("RGB", (300, 200)))
    assert cropped.size == (200, 200)
