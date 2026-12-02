"""DICOM file parsing and conversion to PNG."""

from io import BytesIO
from pathlib import Path

import numpy as np
import pydicom
from PIL import Image

from app.config import ALLOWED_DICOM_EXTENSIONS


def _first_number(value, default: float | None = None) -> float | None:
    """DICOM values can be a single number or a list; return the first."""
    if value is None:
        return default
    try:
        if isinstance(value, (list, tuple, pydicom.multival.MultiValue)):
            value = value[0]
        return float(value)
    except (TypeError, ValueError, IndexError):
        return default


def convert_dicom_to_png(filename: str, content: bytes) -> bytes:
    """Convert DICOM pixel data to 8-bit PNG bytes.

    Only the pixel data is used; patient metadata is never returned.
    """

    # 1. Validate the filename extension.
    extension = Path(filename).suffix.lower()
    if extension not in ALLOWED_DICOM_EXTENSIONS:
        raise ValueError("Unsupported DICOM extension. Use .dcm or .dicom.")

    # 2. Reject empty input.
    if not content:
        raise ValueError("The uploaded DICOM file is empty.")

    # 3. Read the DICOM dataset and its pixel data from memory.
    try:
        dataset = pydicom.dcmread(BytesIO(content), force=False)
    except Exception as exc:
        raise ValueError("The file is not a valid DICOM file.") from exc

    if "PixelData" not in dataset:
        raise ValueError("The DICOM file contains no pixel data.")

    try:
        pixels = dataset.pixel_array.astype(np.float32)
    except Exception as exc:
        raise ValueError(
            "Unable to decode the pixel data. The file may use a compressed "
            "transfer syntax that needs an additional decoder library."
        ) from exc

    samples_per_pixel = int(getattr(dataset, "SamplesPerPixel", 1))
    number_of_frames = int(getattr(dataset, "NumberOfFrames", 1) or 1)

    # Multi-frame grayscale images: use the first frame.
    if samples_per_pixel == 1 and pixels.ndim == 3:
        pixels = pixels[0]
    # Multi-frame colour images: use the first frame.
    elif samples_per_pixel == 3 and number_of_frames > 1 and pixels.ndim == 4:
        pixels = pixels[0]

    if pixels.ndim not in (2, 3):
        raise ValueError("Unsupported DICOM pixel layout.")

    # 4. Apply rescale information when present.
    slope = _first_number(getattr(dataset, "RescaleSlope", None), 1.0)
    intercept = _first_number(getattr(dataset, "RescaleIntercept", None), 0.0)
    pixels = pixels * slope + intercept

    # 5. Map to the 8-bit range, using the window if the file defines one.
    center = _first_number(getattr(dataset, "WindowCenter", None))
    width = _first_number(getattr(dataset, "WindowWidth", None))

    if center is not None and width is not None and width > 1:
        minimum = center - width / 2.0
        maximum = center + width / 2.0
    else:
        minimum = float(np.min(pixels))
        maximum = float(np.max(pixels))

    if maximum > minimum:
        pixels = (np.clip(pixels, minimum, maximum) - minimum) / (
            maximum - minimum
        )
    else:
        pixels = np.zeros_like(pixels)

    # MONOCHROME1 stores low values as white; invert to the usual display.
    if getattr(dataset, "PhotometricInterpretation", "") == "MONOCHROME1":
        pixels = 1.0 - pixels

    pixels = (pixels * 255.0).round().astype(np.uint8)

    # 6. Convert to a PNG file in memory.
    image = Image.fromarray(pixels)
    output = BytesIO()
    image.save(output, format="PNG")
    return output.getvalue()
