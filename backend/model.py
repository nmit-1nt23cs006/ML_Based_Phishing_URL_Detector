"""Run the exported binary gradient boosted trees without training on requests."""
import json
import math
from pathlib import Path

from feature_extractor import extract_features, get_feature_names


def load_model():
    model = json.loads(Path(__file__).with_name("classifier.json").read_text())
    if model["features"] != list(get_feature_names()):
        raise ValueError("Feature order differs from trained model")
    return model


def probability(features, model):
    score = model["bias"]
    for node in model["trees"]:
        while isinstance(node, list):
            index, threshold, left, right = node
            node = left if features[index] <= threshold else right
        score += model["rate"] * node
    return 1 / (1 + math.exp(-score))


def predict_url(url, clf=None):
    features = extract_features(url)
    risk = probability(features, clf or load_model())
    return {
        "label": "Phishing" if risk >= 0.5 else "Safe",
        "confidence": round(100 * max(risk, 1 - risk), 2),
        "features": dict(zip(get_feature_names(), features)),
    }
