"""Model wrappers and deterministic hyperparameter candidates."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

from phase3_baseline import OUTCOMES, historical_probabilities
from pl_model.features import FEATURE_COLUMNS
from pl_model.models.poisson import PoissonGoalsModel

MODEL_FAMILIES: tuple[str, ...] = (
    "historical_freq",
    "elo_logistic",
    "poisson",
    "logistic_engineered",
    "lightgbm",
    "xgboost",
)

MODEL_CANDIDATES: dict[str, list[dict[str, Any]]] = {
    "historical_freq": [{}],
    "elo_logistic": [{"C": 1.0}],
    "poisson": [
        {"l2_reg": 0.01},
        {"l2_reg": 0.1},
        {"l2_reg": 1.0},
    ],
    "logistic_engineered": [
        {"C": 0.01},
        {"C": 0.1},
        {"C": 1.0},
    ],
    "lightgbm": [
        {"learning_rate": 0.03, "max_depth": 3, "n_estimators": 100},
        {"learning_rate": 0.03, "max_depth": 3, "n_estimators": 200},
        {"learning_rate": 0.05, "max_depth": 3, "n_estimators": 100},
        {"learning_rate": 0.05, "max_depth": 5, "n_estimators": 100},
    ],
    "xgboost": [
        {"learning_rate": 0.03, "max_depth": 3, "n_estimators": 100},
        {"learning_rate": 0.03, "max_depth": 3, "n_estimators": 200},
        {"learning_rate": 0.05, "max_depth": 3, "n_estimators": 100},
        {"learning_rate": 0.05, "max_depth": 4, "n_estimators": 100},
    ],
}


def _normalize_triplet(p_h: float, p_d: float, p_a: float) -> tuple[float, float, float]:
    total = float(p_h) + float(p_d) + float(p_a)
    if total <= 0.0:
        raise ValueError(f"Non-positive probability sum: {(p_h, p_d, p_a)}")
    return (float(p_h) / total, float(p_d) / total, float(p_a) / total)


def _reorder_sklearn_probs(
    classes: Any, probs: np.ndarray
) -> list[tuple[float, float, float]]:
    class_list = list(classes)
    if set(class_list) != set(OUTCOMES):
        raise ValueError(f"Expected classes {OUTCOMES}, got {class_list}")
    positions = [class_list.index(outcome) for outcome in OUTCOMES]
    return [
        _normalize_triplet(row[positions[0]], row[positions[1]], row[positions[2]])
        for row in probs
    ]


def _feature_frame(
    matches: list[dict[str, Any]],
    feature_by_id: dict[str, dict[str, Any]],
) -> pd.DataFrame:
    rows = [
        {col: feature_by_id[m["fixture_id"]][col] for col in FEATURE_COLUMNS}
        for m in matches
    ]
    return pd.DataFrame(rows, columns=list(FEATURE_COLUMNS)).astype(np.float64)


def fit_and_predict(
    family: str,
    params: dict[str, Any],
    train_matches: list[dict[str, Any]],
    eval_matches: list[dict[str, Any]],
    feature_by_id: dict[str, dict[str, Any]],
    train_results: list[str] | None = None,
) -> list[tuple[float, float, float]]:
    """Train a model on train_matches and return H/D/A probabilities on eval_matches."""
    y_train = (
        list(train_results)
        if train_results is not None
        else [m["result"] for m in train_matches]
    )

    if family == "historical_freq":
        if train_results is not None:
            patched = [{**m, "result": r} for m, r in zip(train_matches, y_train)]
            probs = historical_probabilities(patched)
        else:
            probs = historical_probabilities(train_matches)
        return [probs for _ in eval_matches]

    if family == "elo_logistic":
        x_tr = np.array(
            [[feature_by_id[m["fixture_id"]]["elo_difference"] / 400.0] for m in train_matches],
            dtype=np.float64,
        )
        x_ev = np.array(
            [[feature_by_id[m["fixture_id"]]["elo_difference"] / 400.0] for m in eval_matches],
            dtype=np.float64,
        )
        clf = LogisticRegression(
            solver="lbfgs",
            C=float(params.get("C", 1.0)),
            max_iter=2000,
        )
        clf.fit(x_tr, y_train)
        if clf.n_iter_.max() >= clf.max_iter:
            raise RuntimeError("elo_logistic did not converge")
        return _reorder_sklearn_probs(clf.classes_, clf.predict_proba(x_ev))

    if family == "poisson":
        if train_results is not None:
            raise ValueError("Shuffled-label sanity check not applicable to goal counts")
        model = PoissonGoalsModel(l2_reg=float(params.get("l2_reg", 0.1)))
        model.fit(train_matches)
        return model.predict_proba(eval_matches)

    x_tr_df = _feature_frame(train_matches, feature_by_id)
    x_ev_df = _feature_frame(eval_matches, feature_by_id)

    if family == "logistic_engineered":
        pipe = Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
            (
                "clf",
                LogisticRegression(
                    solver="lbfgs",
                    C=float(params.get("C", 0.1)),
                    max_iter=2000,
                ),
            ),
        ])
        pipe.fit(x_tr_df, y_train)
        clf = pipe.named_steps["clf"]
        if clf.n_iter_.max() >= clf.max_iter:
            raise RuntimeError("logistic_engineered did not converge")
        return _reorder_sklearn_probs(clf.classes_, pipe.predict_proba(x_ev_df))

    if family == "lightgbm":
        clf = LGBMClassifier(
            objective="multiclass",
            num_class=3,
            learning_rate=float(params["learning_rate"]),
            max_depth=int(params["max_depth"]),
            n_estimators=int(params["n_estimators"]),
            subsample=0.8,
            subsample_freq=1,
            colsample_bytree=0.8,
            min_child_samples=30,
            random_state=42,
            n_jobs=1,
            verbosity=-1,
        )
        clf.fit(x_tr_df, y_train)
        return _reorder_sklearn_probs(clf.classes_, clf.predict_proba(x_ev_df))

    if family == "xgboost":
        y_int = np.array([OUTCOMES.index(r) for r in y_train], dtype=np.int64)
        clf = XGBClassifier(
            objective="multi:softprob",
            num_class=3,
            eval_metric="mlogloss",
            learning_rate=float(params["learning_rate"]),
            max_depth=int(params["max_depth"]),
            n_estimators=int(params["n_estimators"]),
            subsample=0.8,
            colsample_bytree=0.8,
            min_child_weight=10,
            random_state=42,
            n_jobs=1,
        )
        clf.fit(x_tr_df, y_int)
        probs = clf.predict_proba(x_ev_df)
        return [_normalize_triplet(r[0], r[1], r[2]) for r in probs]

    raise ValueError(f"Unknown model family: {family}")
