import logging
import re

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse

from app.config import MAX_UPLOAD_SIZE_MB, OUTPUT_DIR
from app.ml.model_loader import ModelUnavailableError
from app.schemas import AnalysisResponse
from app.services.analysis_service import analyze_image

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/analysis", tags=["Analysis"])

MAX_UPLOAD_SIZE_BYTES = MAX_UPLOAD_SIZE_MB * 1024 * 1024
_HEATMAP_NAME = re.compile(r"^[0-9a-f]{32}\.png$")


@router.post("", response_model=AnalysisResponse)
async def create_analysis(file: UploadFile = File(...)):
    """Upload an image and request an AI analysis."""

    try:
        # Read at most one byte beyond the configured limit.
        content = await file.read(MAX_UPLOAD_SIZE_BYTES + 1)

        if len(content) > MAX_UPLOAD_SIZE_BYTES:
            raise HTTPException(
                status_code=413,
                detail=f"File exceeds {MAX_UPLOAD_SIZE_MB} MB.",
            )

        if not file.filename:
            raise HTTPException(status_code=400, detail="A filename is required.")

        # Model inference is CPU-heavy: keep it off the event loop.
        result = await run_in_threadpool(analyze_image, file.filename, content)
        return AnalysisResponse(**result)

    except HTTPException:
        raise
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except ModelUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        # Keep internal exception details out of the client response.
        logger.exception("Analysis failed")
        raise HTTPException(
            status_code=500,
            detail="Analysis failed. Check the backend logs.",
        ) from exc
    finally:
        await file.close()


@router.get("/heatmaps/{filename}", response_class=FileResponse)
def get_heatmap(filename: str):
    """Return a previously generated heatmap image."""

    # Only accept the exact filenames this service generates.
    if not _HEATMAP_NAME.fullmatch(filename):
        raise HTTPException(status_code=400, detail="Invalid heatmap filename.")

    heatmap_path = OUTPUT_DIR / filename

    if not heatmap_path.is_file():
        raise HTTPException(status_code=404, detail="Heatmap not found.")

    return FileResponse(
        path=heatmap_path,
        media_type="image/png",
        filename=filename,
    )
