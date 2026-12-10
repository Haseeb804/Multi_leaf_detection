from __future__ import annotations

import json
import time
import warnings
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

from app.ml.leaf_features import build_vector, extract_features, load_rgb


Image.MAX_IMAGE_PIXELS = 50_000_000
CROP_ORDER = ("mango", "onion", "sugarcane")


class LeafInferenceEngine:
    def __init__(self, models_dir: Path, crop_min_confidence: float = 0.70):
        import joblib

        self.models_dir = Path(models_dir)
        self.crop_min_confidence = crop_min_confidence
        self.labels = self._read_json("class_labels.json")
        self.metadata = self._read_json("model_metadata.json")
        self.metrics = self._read_json("evaluation_metrics.json")
        self.crop_metadata = self._read_json("crop_classifier_meta.json")
        self.crop_model = self._load_model(joblib, "crop_classifier.joblib")
        self.disease_models: dict[str, Any] = {}
        self.model_load_errors: dict[str, str] = {}
        for crop in CROP_ORDER:
            try:
                self.disease_models[crop] = self._load_model(
                    joblib, f"{crop}_best_model.joblib"
                )
            except Exception as exc:
                self.model_load_errors[crop] = str(exc)
                continue

    def _read_json(self, filename: str) -> dict[str, Any]:
        with (self.models_dir / filename).open(encoding="utf-8") as source:
            return json.load(source)

    def _load_model(self, joblib: Any, filename: str) -> Any:
        path = self.models_dir / filename
        if not path.is_file():
            raise FileNotFoundError(f"Required model file is missing: {path.name}")
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore", message=".*GPU.*CPU.*")
            try:
                model = joblib.load(path)
            except Exception as exc:
                if filename == "onion_best_model.joblib":
                    try:
                        import xgboost

                        version = xgboost.__version__
                    except ImportError:
                        version = "not installed"
                    raise RuntimeError(
                        "XGBoost could not deserialize onion_best_model.joblib "
                        f"with the installed XGBoost {version}. The file matches "
                        "the supplied archive and declares the same XGBoost model "
                        "format version. Its GPU-trained Booster state is being "
                        "rejected by the native library on this machine; verify "
                        "loading in the original training environment or provide "
                        "a CPU-exported copy of this trained Booster."
                    ) from exc
                raise
        for _, step in getattr(model, "steps", []):
            if "device" in step.get_params(deep=False):
                step.set_params(device="cpu")
        return model

    @property
    def loaded_models(self) -> list[str]:
        loaded = ["crop"]
        loaded.extend(crop for crop in CROP_ORDER if crop in self.disease_models)
        return loaded

    def meta(self) -> dict[str, Any]:
        crops = []
        for crop in CROP_ORDER:
            labels = self.labels[crop]
            metric = self.metrics[crop]
            crops.append(
                {
                    "key": crop,
                    "name": labels["crop_name"],
                    "classes": [
                        {"label": label, "display": display_name(label)}
                        for label in labels["class_names"]
                    ],
                    "model": {
                        "description": metric["description"],
                        "test_accuracy": metric["test"]["accuracy"],
                        "test_f1_macro": metric["test"]["f1_macro"],
                        "n_test": metric["n_test"],
                        "level": _reliability_level(
                            metric["test"]["f1_macro"], metric["n_test"]
                        ),
                    },
                }
            )
        return {
            "crops": crops,
            "crop_classifier": {
                "test_accuracy": self.crop_metadata["test"]["accuracy"],
                "n_test": self.crop_metadata["n_test"],
            },
        }

    def predict(self, image_source: bytes, request_id: str) -> dict[str, Any]:
        started = time.perf_counter()
        rgb = load_rgb(image_source)
        features, _ = extract_features(rgb)
        crop_vector = build_vector(
            features, self.crop_metadata["feature_set"]
        ).reshape(1, -1)
        crop_probabilities = self.crop_model.predict_proba(crop_vector)[0]
        crop_classes = [
            self._crop_label(value) for value in self.crop_model.classes_
        ]
        crop_order = np.argsort(crop_probabilities)[::-1]
        crop_candidates = [
            {
                "crop": crop_classes[index],
                "probability": float(crop_probabilities[index]),
            }
            for index in crop_order
        ]
        crop_key = crop_classes[int(crop_order[0])]
        crop_confidence = float(crop_probabilities[int(crop_order[0])])
        crop_name = self.labels[crop_key]["crop_name"]
        common = {
            "request_id": request_id,
            "inference_ms": round((time.perf_counter() - started) * 1000, 2),
            "crop_prediction": crop_name,
            "crop_confidence": crop_confidence,
            "crop_candidates": crop_candidates,
        }
        if crop_confidence < self.crop_min_confidence:
            return {
                "status": "uncertain_crop",
                **common,
                "disease": None,
                "message": (
                    f"Crop confidence {crop_confidence:.0%} is below "
                    f"{self.crop_min_confidence:.0%}; retake the photo with one "
                    "clear leaf from a supported crop."
                ),
            }

        disease_model = self.disease_models.get(crop_key)
        if disease_model is None:
            raise RuntimeError(
                f"The {crop_name} disease model is temporarily unavailable. "
                "No disease estimate can be returned; please try again later."
            )

        disease_metadata = self.metadata[crop_key]
        disease_vector = build_vector(
            features, disease_metadata["feature_set"]
        ).reshape(1, -1)
        probabilities = disease_model.predict_proba(disease_vector)[0]
        class_ids = disease_model.classes_
        class_labels = self.labels[crop_key]["id_to_class"]
        order = np.argsort(probabilities)[::-1]
        predicted_id = int(class_ids[int(order[0])])
        disease = class_labels[str(predicted_id)]
        per_class = self.metrics[crop_key]["per_class"].get(disease, {})
        f1 = float(per_class.get("f1", 0.0))
        support = int(per_class.get("support", 0))
        warnings_list = []
        macro_f1 = float(self.metrics[crop_key]["test"]["f1_macro"])
        if macro_f1 < 0.60:
            warnings_list.append(
                f"The {crop_key} model has limited accuracy; treat this as a hint and confirm with an expert."
            )
        if support < 10:
            warnings_list.append("There were very few test images for this class.")
        reliability = {
            "level": _reliability_level(f1, support),
            "class_test_f1": f1,
            "class_test_support": support,
            "crop_model": {
                "test_accuracy": self.metrics[crop_key]["test"]["accuracy"],
                "test_f1_macro": macro_f1,
                "n_test": self.metrics[crop_key]["n_test"],
            },
            "warnings": warnings_list,
        }
        return {
            "status": "ok",
            **common,
            "crop": crop_name,
            "disease": disease,
            "disease_display": display_name(disease),
            "is_healthy": "healthy" in disease.lower(),
            "disease_confidence": float(probabilities[int(order[0])]),
            "top3_diseases": [
                {
                    "disease": class_labels[str(int(class_ids[int(index)]))],
                    "probability": float(probabilities[int(index)]),
                }
                for index in order[:3]
            ],
            "reliability": reliability,
            "note": "Confidence is a model score, not a guaranteed probability.",
        }

    def _crop_label(self, raw_class: Any) -> str:
        if isinstance(raw_class, (int, np.integer)) or str(raw_class).isdigit():
            classes = self.crop_metadata.get("classes") or CROP_ORDER
            return str(classes[int(raw_class)])
        return str(raw_class)


def _reliability_level(f1: float, support: int) -> str:
    if f1 >= 0.85 and support >= 10:
        return "high"
    if f1 >= 0.60 and support >= 5:
        return "medium"
    return "low"


def display_name(label: str) -> str:
    cleaned = label.replace("_", " ").strip()
    overrides = {
        "brownrust": "Brown rust",
        "brown spot": "Brown spot",
        "pokkah boeng": "Pokkah boeng",
        "stemphylium leaf blight and collectrichum leaf blight": (
            "Stemphylium leaf blight and Colletotrichum leaf blight"
        ),
    }
    return overrides.get(cleaned.lower(), cleaned[:1].upper() + cleaned[1:])