"""
model.py
--------
Trains a Random Forest classifier on the phishing dataset and saves it as a pickle file.
Run this script once before starting the Flask app: `python model.py`
"""

import os
import pickle
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, accuracy_score

from feature_extractor import extract_features

# Paths (relative to this file's location)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATASET_PATH = os.path.join(BASE_DIR, "..", "data", "dataset.csv")
MODEL_PATH = os.path.join(BASE_DIR, "saved_model.pkl")


def train_and_save():
    """Load dataset, extract features, train Random Forest, save model."""

    print("[*] Loading dataset...")
    df = pd.read_csv(DATASET_PATH)
    print(f"    {len(df)} samples found ({df['label'].sum()} phishing, {(df['label'] == 0).sum()} safe)")

    print("[*] Extracting features...")
    X = df["url"].apply(lambda url: extract_features(url))
    X = pd.DataFrame(X.tolist())
    y = df["label"]

    # Split for evaluation
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    print("[*] Training Random Forest classifier...")
    clf = RandomForestClassifier(
        n_estimators=100,
        max_depth=10,
        random_state=42,
        class_weight="balanced"   # handles class imbalance gracefully
    )
    clf.fit(X_train, y_train)

    # Evaluate on held-out test set
    y_pred = clf.predict(X_test)
    acc = accuracy_score(y_test, y_pred)
    print(f"\n[+] Test Accuracy: {acc:.2%}")
    print(classification_report(y_test, y_pred, target_names=["Safe", "Phishing"]))

    # Persist model
    with open(MODEL_PATH, "wb") as f:
        pickle.dump(clf, f)
    print(f"[+] Model saved to: {MODEL_PATH}")


def load_model():
    """Load and return the persisted classifier. Trains it first if missing."""
    if not os.path.exists(MODEL_PATH):
        print("[!] Model not found. Training now...")
        train_and_save()

    with open(MODEL_PATH, "rb") as f:
        clf = pickle.load(f)
    return clf


def predict_url(url: str, clf=None) -> dict:
    """
    Predict whether a URL is phishing or safe.

    Returns:
        {
            "label": "Phishing" | "Safe",
            "confidence": float (0–100),
            "features": dict
        }
    """
    if clf is None:
        clf = load_model()

    features = extract_features(url)
    features_2d = [features]

    prediction = clf.predict(features_2d)[0]
    probabilities = clf.predict_proba(features_2d)[0]

    label = "Phishing" if prediction == 1 else "Safe"
    # Confidence = probability of the predicted class
    confidence = round(float(max(probabilities)) * 100, 2)

    from feature_extractor import get_feature_names
    feature_dict = dict(zip(get_feature_names(), features))

    return {
        "label": label,
        "confidence": confidence,
        "features": feature_dict
    }


if __name__ == "__main__":
    train_and_save()
