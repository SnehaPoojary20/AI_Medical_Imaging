"""Orchestrates validation, inference, Grad-CAM and persistence."""

import threading
from uuid import uuid4

from app import database
from app.config import DISCLAIMER, OUTPUT_DIR
from app.ml.gradcam import generate_gradcam
from app.ml.inference import get_model, predict_tensor, prepare_tensor
from app.utils.validators import validate_image_upload

# Grad-CAM attaches hooks to the shared model, so analyses run one at a time.
_ANALYSIS_LOCK = threading.Lock()


def analyze_image(filename: str, content: bytes) -> dict:
    """Validate an image, run inference, save a Grad-CAM heatmap and the study."""

    # 1. Validate the uploaded file.
    validate_image_upload(filename, content)

    # 2. Decode and preprocess once; use the result for both steps below.
    display_image, tensor = prepare_tensor(content)
    model = get_model()

    with _ANALYSIS_LOCK:
        # 3. Model inference.
        prediction = predict_tensor(model, tensor)

        # 4. Grad-CAM heatmap for the top-scoring output.
        heatmap = generate_gradcam(
            model=model,
            input_tensor=tensor,
            original_image=display_image,
            target_class=prediction["class_index"],
        )

    # 5. Save the heatmap under a unique filename.
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    heatmap_filename = f"{uuid4().hex}.png"
    heatmap.save(OUTPUT_DIR / heatmap_filename, format="PNG")
    heatmap_url = f"/api/analysis/heatmaps/{heatmap_filename}"

    # 6. Store the model output so later reviews can reference it.
    study_id = uuid4().hex
    database.create_study(
        study_id=study_id,
        model_name=prediction["model_name"],
        prediction=prediction["prediction"],
        confidence=prediction["confidence"],
        heatmap_url=heatmap_url,
    )

    return {
        "study_id": study_id,
        "model_name": prediction["model_name"],
        "prediction": prediction["prediction"],
        "confidence": prediction["confidence"],
        "findings": prediction["findings"],
        "heatmap_url": heatmap_url,
        "disclaimer": DISCLAIMER,
    }
