from fastapi import APIRouter

from app.config import XRV_WEIGHTS
from app.ml.model_loader import DEVICE, MODEL_NAME, is_model_loaded

router = APIRouter(prefix="/api/health", tags=["Health"])


@router.get("/model-status")
def model_status():
    """Report model details and whether it is loaded in memory.

    The model is loaded lazily on the first analysis request, so
    ``loaded`` is ``false`` until then. This endpoint never triggers a load.
    """
    return {
        "model_name": MODEL_NAME,
        "weights": XRV_WEIGHTS,
        "device": str(DEVICE),
        "loaded": is_model_loaded(),
    }
