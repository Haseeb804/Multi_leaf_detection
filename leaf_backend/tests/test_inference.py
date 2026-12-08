from __future__ import annotations

from io import BytesIO
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from app.ml.inference import LeafInferenceEngine


MODELS = Path(__file__).parents[1] / "models"
pytestmark = pytest.mark.skipif(
    not (MODELS / "crop_classifier.joblib").is_file(), reason="trained model files are missing"
)


def encoded_image(array: np.ndarray) -> bytes:
    output = BytesIO()
    Image.fromarray(array).save(output, format="PNG")
    return output.getvalue()


def test_real_models_return_ranked_prediction_schema() -> None:
    engine = LeafInferenceEngine(MODELS)
    image = encoded_image(np.random.default_rng(42).integers(0, 256, (240, 240, 3), dtype=np.uint8))
    result = engine.predict(image, "test-request")
    assert result["status"] in {"ok", "uncertain_crop"}
    assert result["request_id"] == "test-request"
    assert result["crop_candidates"] == sorted(
        result["crop_candidates"], key=lambda item: item["probability"], reverse=True
    )
    if result["status"] == "ok":
        assert len(result["top3_diseases"]) == 3
        assert result["top3_diseases"] == sorted(
            result["top3_diseases"], key=lambda item: item["probability"], reverse=True
        )
        assert result["disease"] in engine.labels[result["crop"].lower()]["class_names"]


def test_uncertain_crop_branch_and_corrupt_image() -> None:
    engine = LeafInferenceEngine(MODELS, crop_min_confidence=1.01)
    image = encoded_image(np.zeros((64, 64, 3), dtype=np.uint8))
    result = engine.predict(image, "uncertain")
    assert result["status"] == "uncertain_crop"
    assert result["disease"] is None
    with pytest.raises(ValueError):
        engine.predict(b"not an image", "corrupt")