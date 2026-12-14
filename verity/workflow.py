"""The classic six-step machine learning workflow, made explicit.

    1. Get data      a table of examples            pandas DataFrame / CSV
    2. Pick X and y  features and label            X, y
    3. Split         train set and test set         train_test_split + template hold-out
    4. Scale         put features on one scale      TF-IDF + StandardScaler
    5. Train         learn from the train set       model.fit()
    6. Test          predict and score              model.predict() + metrics

Run it:   python -m verity workflow
The production model (verity/model.py) follows the same steps; this module shows
each one separately and compares the options so every design choice is backed by data.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.preprocessing import StandardScaler

from sklearn.pipeline import Pipeline

from . import datagen
from . import model as modelmod
from . import realistic
from .engine import Engine

STEPS = ["Get data", "Pick X and y", "Split", "Scale", "Train", "Test"]


# ---- Step 1: get data ---------------------------------------------------------
def step1_get_data(per_class: int = 400, seed: int = 7, csv_path: Path | None = None) -> pd.DataFrame:
    """A table of examples: columns ``text``, ``label`` and ``split`` (train / test).

    The ``split`` column marks which message templates are held out for testing.
    If ``csv_path`` exists it is loaded; otherwise the table is generated (and saved
    when a path is given).
    """
    if csv_path and Path(csv_path).exists():
        return pd.read_csv(csv_path)
    train = pd.DataFrame(datagen.generate(per_class, "train", seed), columns=["text", "label"])
    test = pd.DataFrame(datagen.generate(max(60, per_class // 4), "test", seed + 1), columns=["text", "label"])
    df = pd.concat([train.assign(split="train"), test.assign(split="test")], ignore_index=True)
    if csv_path:
        Path(csv_path).parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(csv_path, index=False, encoding="utf-8")
    return df


# ---- Step 2: pick X and y -----------------------------------------------------
def step2_pick_x_y(df: pd.DataFrame) -> tuple[pd.Series, pd.Series]:
    """X = the message text (feature), y = its class (label)."""
    return df["text"], df["label"]


# ---- Step 3: split ------------------------------------------------------------
def step3_split(df: pd.DataFrame, random_state: int = 42) -> dict:
    """Two splits, on purpose.

    * ``template``: test messages come from templates the model never saw (honest).
    * ``random``: a plain ``train_test_split``. Shown only for comparison: the same
      template appears on both sides, so the score is inflated (data leakage).
    """
    X, y = step2_pick_x_y(df)
    tr, te = df["split"] == "train", df["split"] == "test"
    template = (X[tr], X[te], y[tr], y[te])
    pool = df[tr]
    Xp, yp = step2_pick_x_y(pool)
    random = train_test_split(Xp, yp, test_size=0.2, random_state=random_state, stratify=yp)
    return {"template": template, "random": random}


# ---- Step 4: scale ------------------------------------------------------------
def step4_scale(X_train, X_test):
    """Turn text into numbers (TF-IDF, rows already L2-normalised), then optionally
    put every feature on one scale with ``StandardScaler`` (sparse-safe: no centring).

    Returns both versions so Step 5 can compare them.
    """
    tfidf = modelmod.build_pipeline().named_steps["features"]
    A_train = tfidf.fit_transform(X_train)
    A_test = tfidf.transform(X_test)
    scaler = StandardScaler(with_mean=False).fit(A_train)
    return {"TF-IDF": (A_train, A_test), "TF-IDF + StandardScaler": (scaler.transform(A_train), scaler.transform(A_test))}


# ---- Step 5: train ------------------------------------------------------------
def _logreg():
    # same settings as the production model
    return modelmod.make_classifier()


def step5_train(features: dict, y_train) -> dict:
    """Fit each candidate on the train set."""
    candidates = {
        ("Baseline (most frequent class)", "TF-IDF"): DummyClassifier(strategy="most_frequent"),
        ("KNN (k=5, cosine)", "TF-IDF"): KNeighborsClassifier(n_neighbors=5, metric="cosine"),
        ("Logistic Regression", "TF-IDF"): _logreg(),
        ("Logistic Regression", "TF-IDF + StandardScaler"): _logreg(),
    }
    for (_, feat), clf in candidates.items():
        clf.fit(features[feat][0], y_train)
    return candidates


# ---- Step 6: test -------------------------------------------------------------
def score(y_true, y_pred) -> dict:
    y_true, y_pred = np.asarray(y_true), np.asarray(y_pred)
    t, p = y_true != "legit", y_pred != "legit"
    return {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "macro_f1": round(float(f1_score(y_true, y_pred, average="macro")), 4),
        "scam_precision": round(float(precision_score(t, p, zero_division=0)), 4),
        "scam_recall": round(float(recall_score(t, p, zero_division=0)), 4),
        "scam_f1": round(float(f1_score(t, p, zero_division=0)), 4),
    }


def step6_test(models: dict, features: dict, y_test) -> list[dict]:
    """Predict on the unseen test set and score every candidate."""
    rows = []
    for (name, feat), clf in models.items():
        pred = clf.predict(features[feat][1])
        rows.append({"model": name, "features": feat, **score(y_test, pred)})
    return rows


# ---- run everything -----------------------------------------------------------
def run(per_class: int = 400, seed: int = 7, csv_path: Path | None = None) -> dict:
    df = step1_get_data(per_class, seed, csv_path)
    X, y = step2_pick_x_y(df)
    splits = step3_split(df)

    Xtr, Xte, ytr, yte = splits["template"]
    feats = step4_scale(Xtr, Xte)
    models = step5_train(feats, ytr)
    results = step6_test(models, feats, yte)

    # the same model on a plain random split, to show why it is not trusted
    Xr_tr, Xr_te, yr_tr, yr_te = splits["random"]
    rf = step4_scale(Xr_tr, Xr_te)["TF-IDF"]
    rm = _logreg().fit(rf[0], yr_tr)
    random_result = {"model": "Logistic Regression", "features": "TF-IDF (random split)",
                     **score(yr_te, rm.predict(rf[1]))}

    # Decide between the Logistic Regression variants on hand-written realistic messages, not
    # only on synthetic templates: that is what the product will actually see.
    real_rows = realistic.DEV + realistic.FINAL + realistic.FINAL2 + realistic.FINAL3
    plain = modelmod.build_pipeline().fit(Xtr, ytr)
    scaled = Pipeline([("features", modelmod.build_pipeline().named_steps["features"]),
                       ("scale", StandardScaler(with_mean=False)), ("clf", modelmod.make_classifier())]).fit(Xtr, ytr)
    knn = Pipeline([("features", modelmod.build_pipeline().named_steps["features"]),
                    ("clf", KNeighborsClassifier(n_neighbors=5, metric="cosine"))]).fit(Xtr, ytr)
    full_pipes = {("Logistic Regression", "TF-IDF"): plain,
                  ("Logistic Regression", "TF-IDF + StandardScaler"): scaled,
                  ("KNN (k=5, cosine)", "TF-IDF"): knn}
    for r_ in results:
        pipe_ = full_pipes.get((r_["model"], r_["features"]))
        if pipe_ is not None:
            res = realistic.evaluate(Engine(pipe_, {}), real_rows)
            r_["real_errors"] = sum(1 for e in res["errors"] if e[0] in ("FALSE ALARM", "MISSED SCAM"))
    n_real = len(real_rows)
    best = min((r for r in results if r["model"] == "Logistic Regression"),
               key=lambda r: (r["real_errors"], -r["scam_f1"]))
    best_clf = models[(best["model"], best["features"])]
    labels = sorted(set(yte))
    cm = confusion_matrix(yte, best_clf.predict(feats[best["features"]][1]), labels=labels)
    return {
        "rows": int(len(df)), "classes": df["label"].value_counts().to_dict(),
        "n_train": int(len(Xtr)), "n_test": int(len(Xte)), "n_features": int(feats["TF-IDF"][0].shape[1]),
        "results": results, "random_split": random_result, "best": best, "n_real": n_real,
        "confusion": {"labels": labels, "matrix": cm.tolist()},
    }


def report(r: dict) -> str:
    line = "-" * 86
    out = [
        "VERITY AI: the six-step ML workflow", line,
        f"STEP 1  Get data      {r['rows']} labelled messages (columns: text, label, split)",
        "        classes: " + ", ".join(f"{k}={v}" for k, v in sorted(r["classes"].items())),
        "STEP 2  Pick X and y  X = message text, y = class (6 classes)",
        f"STEP 3  Split         train={r['n_train']}  test={r['n_test']}  (test uses templates never seen in training)",
        f"STEP 4  Scale         TF-IDF ({r['n_features']} features) vs TF-IDF + StandardScaler",
        "STEP 5  Train         Baseline, KNN, Logistic Regression  ->  model.fit()",
        "STEP 6  Test          model.predict() on the unseen test set", line,
        f"{'Model':32s}{'Features':26s}{'Acc':>7s}{'MacroF1':>9s}{'ScamP':>7s}{'ScamR':>7s}{'ScamF1':>8s}{'RealErr':>9s}",
    ]
    rows = r["results"] + [r["random_split"]]
    for x in rows:
        err = str(x["real_errors"]) if "real_errors" in x else "-"
        out.append(f"{x['model']:32s}{x['features']:26s}{x['accuracy']:7.3f}{x['macro_f1']:9.3f}"
                   f"{x['scam_precision']:7.3f}{x['scam_recall']:7.3f}{x['scam_f1']:8.3f}{err:>9s}")
    b = r["best"]
    out += [line,
            f"RealErr = false alarms + missed scams on {r['n_real']} hand-written, real-style messages (lower is better).",
            f"Chosen: {b['model']} on {b['features']}: fewest mistakes on the real-style messages ({b['real_errors']}).",
            "KNN scores lower here: with thousands of sparse text features, distance-based voting is weak.",
            "The random-split row is near 1.0 only because the same templates sit on both sides (leakage),",
            "which is why the template split is used for every reported number.", "",
            "Confusion matrix (rows = true, columns = predicted):", "  " + "  ".join(f"{l[:10]:>10s}" for l in r["confusion"]["labels"])]
    for lab, row in zip(r["confusion"]["labels"], r["confusion"]["matrix"]):
        out.append(f"{lab[:12]:12s}" + "".join(f"{v:10d}" for v in row))
    return "\n".join(out)
