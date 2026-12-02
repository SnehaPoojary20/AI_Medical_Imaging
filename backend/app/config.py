"""Application configuration.

Values can be overridden with environment variables or a local ``.env`` file
(see ``.env.example``).
"""

import os
from pathlib import Path

from dotenv import load_dotenv

APP_DIR = Path(__file__).resolve().parent
BACKEND_DIR = APP_DIR.parent

# Load backend/.env if it exists (real environment variables take priority).
load_dotenv(BACKEND_DIR / ".env")

APP_NAME = "AI-Assisted Medical Imaging and Diagnosis System"
APP_VERSION = "1.0.0"

# Comma-separated list of browser origins allowed to call the API.
FRONTEND_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "FRONTEND_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    ).split(",")
    if origin.strip()
]

DATABASE_PATH = Path(
    os.getenv("DATABASE_PATH", str(BACKEND_DIR / "medical_imaging.db"))
)

# Where generated Grad-CAM heatmap PNGs are stored.
OUTPUT_DIR = Path(
    os.getenv("OUTPUT_DIR", str(BACKEND_DIR / "data" / "outputs"))
)

MAX_UPLOAD_SIZE_MB = int(os.getenv("MAX_UPLOAD_SIZE_MB", "10"))
ALLOWED_IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg"}
ALLOWED_DICOM_EXTENSIONS = {".dcm", ".dicom"}

# Pretrained chest X-ray weights from the TorchXRayVision project.
XRV_WEIGHTS = os.getenv("XRV_WEIGHTS", "densenet121-res224-all")

DISCLAIMER = "For educational purposes only — not for clinical use."
