"""Machine learning module for TaskWise task priority prediction.

Trains and serves a Scikit-learn RandomForestClassifier on a synthetic
demonstration dataset to classify tasks into High, Medium, or Low priority.
Note: Because the model is trained on synthetic demonstration data, its
predictions are intended for demonstration and productivity guidance rather
than guaranteed real-world outcomes.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import train_test_split

BASE_DIR = Path(__file__).resolve().parent
MODEL_DIR = BASE_DIR / "models"
MODEL_PATH = MODEL_DIR / "priority_model.pkl"

PRIORITY_CLASSES = ["High", "Medium", "Low"]

DIFFICULTY_MAP = {
    "Easy": 1,
    "Medium": 2,
    "Hard": 3,
}

CATEGORY_MAP = {
    "Academic": 0,
    "Work": 1,
    "Project": 2,
    "Personal": 3,
    "Other": 4,
}

# Relative domain urgency weight used during synthetic dataset generation
CATEGORY_WEIGHT_FOR_SYNTH = {
    "Academic": 0.9,
    "Work": 1.0,
    "Project": 0.85,
    "Other": 0.45,
    "Personal": 0.35,
}

FEATURE_NAMES = [
    "remaining_hours",
    "difficulty_num",
    "estimated_hours",
    "category_encoded",
    "workload_indicator",
    "description_length",
]

FEATURE_LABELS = {
    "remaining_hours": "Deadline Urgency (Remaining Hours)",
    "difficulty_num": "Task Difficulty",
    "estimated_hours": "Estimated Duration (Hours)",
    "category_encoded": "Task Category",
    "workload_indicator": "Workload Pressure Index",
    "description_length": "Description Length",
}

RANDOM_STATE = 42


def compute_workload_indicator(remaining_hours: float, estimated_hours: float) -> float:
    """Compute required daily pace (hours/day) capped at 100 for numerical stability."""
    effective_hours = max(float(remaining_hours), 1.0)
    raw_workload = (max(float(estimated_hours), 0.1) / effective_hours) * 24.0
    return round(min(raw_workload, 100.0), 4)


def extract_features(
    deadline: datetime | str,
    difficulty: str,
    estimated_hours: float,
    category: str,
    description: str = "",
    reference_time: datetime | None = None,
) -> dict[str, float]:
    """Engineer the 6 model input features from raw task fields."""
    now = reference_time or datetime.now()

    if isinstance(deadline, str):
        parsed_deadline = parse_deadline_str(deadline)
    elif isinstance(deadline, datetime):
        parsed_deadline = deadline
    else:
        raise ValueError("Deadline must be a datetime object or valid date string.")

    raw_remaining = (parsed_deadline - now).total_seconds() / 3600.0
    # Clamp remaining hours so extreme past/future tasks remain within training support
    remaining_hours = float(np.clip(raw_remaining, -48.0, 720.0))

    difficulty_num = float(DIFFICULTY_MAP.get(difficulty, 2))
    est_hours = float(np.clip(float(estimated_hours), 0.25, 40.0))
    category_encoded = float(CATEGORY_MAP.get(category, CATEGORY_MAP["Other"]))
    workload_indicator = compute_workload_indicator(remaining_hours, est_hours)
    description_length = float(len((description or "").strip()))

    return {
        "remaining_hours": round(remaining_hours, 2),
        "difficulty_num": difficulty_num,
        "estimated_hours": est_hours,
        "category_encoded": category_encoded,
        "workload_indicator": workload_indicator,
        "description_length": description_length,
    }


def parse_deadline_str(deadline_str: str) -> datetime:
    """Parse stored or user-supplied deadline strings safely."""
    cleaned = (deadline_str or "").strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            return datetime.strptime(cleaned, fmt)
        except ValueError:
            continue
    try:
        return datetime.fromisoformat(cleaned)
    except ValueError as exc:
        raise ValueError(f"Invalid deadline format: '{deadline_str}'") from exc


def generate_synthetic_dataset(
    n_samples: int = 1500,
    random_state: int = RANDOM_STATE,
) -> pd.DataFrame:
    """Generate a realistic synthetic task dataset for priority classification.

    Simulates student and professional tasks across varying deadline windows,
    difficulties, estimated durations, categories, and description lengths.
    """
    rng = np.random.default_rng(random_state)

    categories = list(CATEGORY_MAP.keys())
    difficulties = list(DIFFICULTY_MAP.keys())

    # Sample deadline horizons from urgent (few hours / slightly overdue) to 14 days
    horizon_buckets = rng.choice(
        ["overdue_or_critical", "short", "medium", "long"],
        size=n_samples,
        p=[0.18, 0.30, 0.30, 0.22],
    )
    remaining_hours = np.empty(n_samples, dtype=float)
    for idx, bucket in enumerate(horizon_buckets):
        if bucket == "overdue_or_critical":
            remaining_hours[idx] = rng.uniform(-12.0, 18.0)
        elif bucket == "short":
            remaining_hours[idx] = rng.uniform(18.0, 60.0)
        elif bucket == "medium":
            remaining_hours[idx] = rng.uniform(60.0, 144.0)
        else:
            remaining_hours[idx] = rng.uniform(144.0, 360.0)

    difficulty_choices = rng.choice(difficulties, size=n_samples, p=[0.30, 0.40, 0.30])
    difficulty_num = np.array([DIFFICULTY_MAP[d] for d in difficulty_choices], dtype=float)

    category_choices = rng.choice(categories, size=n_samples, p=[0.28, 0.28, 0.20, 0.16, 0.08])
    category_encoded = np.array([CATEGORY_MAP[c] for c in category_choices], dtype=float)
    category_weights = np.array(
        [CATEGORY_WEIGHT_FOR_SYNTH[c] for c in category_choices], dtype=float
    )

    # Estimated hours correlates gently with difficulty for realism
    base_hours = np.where(
        difficulty_num == 3,
        rng.uniform(2.0, 10.0, size=n_samples),
        np.where(
            difficulty_num == 2,
            rng.uniform(1.0, 6.0, size=n_samples),
            rng.uniform(0.5, 3.5, size=n_samples),
        ),
    )
    estimated_hours = np.round(base_hours, 2)

    description_length = rng.integers(10, 260, size=n_samples).astype(float)

    workload_indicator = np.array(
        [
            compute_workload_indicator(rem, est)
            for rem, est in zip(remaining_hours, estimated_hours)
        ],
        dtype=float,
    )

    # Latent realistic priority score with mild human noise (~5% boundary variance)
    urgency_score = np.where(
        remaining_hours <= 24.0,
        4.2,
        np.where(
            remaining_hours <= 48.0,
            2.9,
            np.where(remaining_hours <= 96.0, 1.8, np.where(remaining_hours <= 168.0, 0.9, 0.3)),
        ),
    )
    difficulty_score = (difficulty_num - 1.0) * 1.15
    duration_score = np.clip(estimated_hours / 3.0, 0.1, 2.5)
    workload_bonus = np.clip(workload_indicator / 6.0, 0.0, 2.2)
    desc_bonus = np.where(description_length > 120, 0.25, 0.0)
    noise = rng.normal(0.0, 0.35, size=n_samples)

    total_score = (
        urgency_score
        + difficulty_score
        + duration_score
        + workload_bonus
        + category_weights
        + desc_bonus
        + noise
    )

    labels = np.where(
        total_score >= 6.4,
        "High",
        np.where(total_score >= 3.9, "Medium", "Low"),
    )

    return pd.DataFrame(
        {
            "remaining_hours": np.round(remaining_hours, 2),
            "difficulty_num": difficulty_num,
            "estimated_hours": estimated_hours,
            "category_encoded": category_encoded,
            "workload_indicator": workload_indicator,
            "description_length": description_length,
            "priority": labels,
        }
    )


def train_and_save_model(
    n_samples: int = 1500,
    random_state: int = RANDOM_STATE,
    model_path: Path = MODEL_PATH,
) -> dict[str, Any]:
    """Train the Random Forest Classifier, evaluate it, and persist via Joblib."""
    df = generate_synthetic_dataset(n_samples=n_samples, random_state=random_state)

    X = df[FEATURE_NAMES]
    y = df["priority"]

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.20,
        random_state=random_state,
        stratify=y,
    )

    clf = RandomForestClassifier(
        n_estimators=180,
        max_depth=10,
        min_samples_split=5,
        min_samples_leaf=2,
        random_state=random_state,
        n_jobs=-1,
    )
    clf.fit(X_train, y_train)

    y_pred = clf.predict(X_test)

    accuracy = float(accuracy_score(y_test, y_pred))
    precision = float(precision_score(y_test, y_pred, average="weighted", zero_division=0))
    recall = float(recall_score(y_test, y_pred, average="weighted", zero_division=0))
    f1 = float(f1_score(y_test, y_pred, average="weighted", zero_division=0))
    cm = confusion_matrix(y_test, y_pred, labels=PRIORITY_CLASSES).tolist()
    report = classification_report(
        y_test,
        y_pred,
        labels=PRIORITY_CLASSES,
        output_dict=True,
        zero_division=0,
    )

    importances = {
        FEATURE_LABELS[name]: round(float(score), 4)
        for name, score in zip(FEATURE_NAMES, clf.feature_importances_)
    }

    bundle: dict[str, Any] = {
        "model": clf,
        "algorithm": "Random Forest Classifier (Scikit-learn)",
        "feature_names": FEATURE_NAMES,
        "feature_labels": FEATURE_LABELS,
        "classes": PRIORITY_CLASSES,
        "train_size": int(len(X_train)),
        "test_size": int(len(X_test)),
        "total_samples": int(len(df)),
        "random_state": random_state,
        "metrics": {
            "accuracy": round(accuracy, 4),
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1_score": round(f1, 4),
            "confusion_matrix": cm,
            "classification_report": report,
        },
        "feature_importances": importances,
        "class_distribution": y.value_counts().to_dict(),
        "trained_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }

    model_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, model_path)
    return bundle


def load_model_bundle(
    model_path: Path = MODEL_PATH,
    force_retrain: bool = False,
) -> dict[str, Any]:
    """Load the saved model bundle from disk, or train if missing/corrupted."""
    if not force_retrain and model_path.exists():
        try:
            bundle = joblib.load(model_path)
            required_keys = {"model", "feature_names", "metrics", "feature_importances"}
            if isinstance(bundle, dict) and required_keys.issubset(bundle.keys()):
                return bundle
        except Exception:
            # Corrupted or incompatible pickle: fall through to clean retrain
            pass

    return train_and_save_model(model_path=model_path)


def predict_priority(
    deadline: datetime | str,
    difficulty: str,
    estimated_hours: float,
    category: str,
    description: str = "",
    bundle: dict[str, Any] | None = None,
    reference_time: datetime | None = None,
) -> tuple[str, dict[str, float]]:
    """Predict task priority ('High', 'Medium', 'Low') and class probabilities."""
    active_bundle = bundle or load_model_bundle()
    model: RandomForestClassifier = active_bundle["model"]

    features = extract_features(
        deadline=deadline,
        difficulty=difficulty,
        estimated_hours=estimated_hours,
        category=category,
        description=description,
        reference_time=reference_time,
    )
    feature_df = pd.DataFrame([features], columns=FEATURE_NAMES)

    predicted_label = str(model.predict(feature_df)[0])
    probs_array = model.predict_proba(feature_df)[0]
    class_probs = {
        str(cls): round(float(prob), 4)
        for cls, prob in zip(model.classes_, probs_array)
    }
    return predicted_label, class_probs
