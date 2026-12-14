"""Training, evaluation and persistence of the Verity AI classifier."""
from __future__ import annotations

import hashlib
import json
import re
import time
import warnings
from pathlib import Path

import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (classification_report, confusion_matrix, f1_score,
                             precision_score, recall_score)
from sklearn.pipeline import FeatureUnion, Pipeline

from . import datagen

__version__ = "1.0.0"

# sklearn >=1.10 deprecates `C` in favour of `alpha`; we keep `C` for compatibility
# with older releases pinned in requirements.txt.
warnings.filterwarnings("ignore", category=FutureWarning, module=r"sklearn\.linear_model.*")


def normalize(text: str) -> str:
    """Lower-case and collapse digits so '0300-123' and '0312-987' look alike."""
    return re.sub(r"\d", "0", text.lower())


def make_classifier() -> LogisticRegression:
    """The production classifier. Settings were chosen on hand-written realistic messages
    (see verity/realistic.py): no class re-weighting keeps normal chat normal, and a fairly
    strong regularisation (C=5) generalises better than a weak one."""
    return LogisticRegression(C=5.0, max_iter=3000, class_weight=None)


def build_pipeline() -> Pipeline:
    features = FeatureUnion([
        ("word", TfidfVectorizer(preprocessor=normalize, ngram_range=(1, 2),
                                 sublinear_tf=True, min_df=2)),
        ("char", TfidfVectorizer(preprocessor=normalize, analyzer="char_wb",
                                 ngram_range=(3, 5), sublinear_tf=True, min_df=3)),
    ])
    return Pipeline([("features", features), ("clf", make_classifier())])


def evaluate(pipe: Pipeline, rows: list[tuple[str, str]]) -> dict:
    texts = [t for t, _ in rows]
    y = [l for _, l in rows]
    pred = pipe.predict(texts)
    y_bin = [l != "legit" for l in y]
    p_bin = [l != "legit" for l in pred]
    return {
        "samples": len(rows),
        "accuracy": round(float(np.mean(np.array(pred) == np.array(y))), 4),
        "macro_f1": round(float(f1_score(y, pred, average="macro")), 4),
        "scam_precision": round(float(precision_score(y_bin, p_bin)), 4),
        "scam_recall": round(float(recall_score(y_bin, p_bin)), 4),
        "scam_f1": round(float(f1_score(y_bin, p_bin)), 4),
        "labels": list(pipe.classes_),
        "confusion_matrix": confusion_matrix(y, pred, labels=pipe.classes_).tolist(),
        "report": classification_report(y, pred, output_dict=True, zero_division=0),
    }


def evaluate_system(pipe: Pipeline, rows: list[tuple[str, str]]) -> dict:
    """End-to-end metrics: ML + forensic signals, as users actually experience it."""
    from .engine import Engine
    eng = Engine(pipe, {})
    flagged = [eng.analyze(t, explain=False)["verdict"] != "safe" for t, _ in rows]
    truth = [l != "legit" for _, l in rows]
    return {
        "scam_precision": round(float(precision_score(truth, flagged)), 4),
        "scam_recall": round(float(recall_score(truth, flagged)), 4),
        "scam_f1": round(float(f1_score(truth, flagged)), 4),
    }


def train(extra: list[tuple[str, str]] | None = None, per_class: int = 400,
          seed: int = 7) -> tuple[Pipeline, dict]:
    """Train on synthetic data (+ optional real feedback) and evaluate on
    held-out *templates* the model never saw.

    The six standard ML steps (see ``verity/workflow.py`` for each one run separately):
    1 get data, 2 pick X and y, 3 split (template hold-out), 4 scale (TF-IDF inside the
    pipeline), 5 train (``fit``), 6 test (``evaluate``).
    """
    rows = datagen.generate(per_class, "train", seed)
    if extra:
        rows = rows + list(extra) * 5  # real, human-verified data counts more
    test = datagen.generate(max(60, per_class // 4), "test", seed + 1)
    pipe = build_pipeline()
    started = time.time()
    pipe.fit([t for t, _ in rows], [l for _, l in rows])
    meta = {
        "version": time.strftime("%Y%m%d-%H%M%S"),
        "package_version": __version__,
        "trained_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "train_samples": len(rows),
        "feedback_samples": len(extra or []),
        "train_seconds": round(time.time() - started, 2),
        "metrics": evaluate(pipe, test),
    }
    meta["metrics"]["system"] = evaluate_system(pipe, test)
    return pipe, meta


def save(pipe: Pipeline, meta: dict, model_dir: Path) -> Path:
    model_dir.mkdir(parents=True, exist_ok=True)
    path = model_dir / "model.joblib"
    joblib.dump(pipe, path)
    meta = dict(meta, sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    (model_dir / "metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return path


def load(model_dir: Path) -> tuple[Pipeline, dict]:
    path = model_dir / "model.joblib"
    meta = json.loads((model_dir / "metadata.json").read_text(encoding="utf-8"))
    if hashlib.sha256(path.read_bytes()).hexdigest() != meta.get("sha256"):
        raise RuntimeError("Model file failed integrity check (sha256 mismatch).")
    return joblib.load(path), meta


def ensure_model(model_dir: Path) -> tuple[Pipeline, dict]:
    """Load the saved model, training one on first run."""
    try:
        return load(model_dir)
    except (FileNotFoundError, RuntimeError):
        pipe, meta = train()
        save(pipe, meta, model_dir)
        return pipe, meta
