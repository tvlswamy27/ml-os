"""
The model pipeline: every step that learns from data lives inside one sklearn
Pipeline, so what is cross-validated is exactly what is saved and used.

This file depends only on numpy, pandas and scikit-learn. A copy is exported
with each project so it can be read and rerun on its own.
"""

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier, DummyRegressor
from sklearn.ensemble import (
    HistGradientBoostingClassifier,
    HistGradientBoostingRegressor,
    RandomForestClassifier,
    RandomForestRegressor,
)
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

SEED = 42


def clean_values(frame, spellings=None, placeholders=None):
    """
    Merge spellings of the same category and blank out placeholder codes such as 9999.

    spellings:    {column: {lower-case text: spelling to use}}
    placeholders: {column: [codes that really mean "unknown"]}
    """
    frame = frame.copy()
    for column, mapping in (spellings or {}).items():
        if column in frame.columns:
            values = frame[column].astype(object)
            frame[column] = values.map(lambda v: mapping.get(str(v).strip().lower(), v), na_action="ignore")
    for column, codes in (placeholders or {}).items():
        if column in frame.columns:
            numbers = pd.to_numeric(frame[column], errors="coerce")
            frame[column] = numbers.mask(numbers.isin(codes))
    return frame


class PrepareColumns(BaseEstimator, TransformerMixin):
    """Select the input columns, clean their values, fix types and add ratio features."""

    def __init__(self, numeric=(), categorical=(), ratios=(), spellings=None, placeholders=None):
        self.numeric = numeric
        self.categorical = categorical
        self.ratios = ratios
        self.spellings = spellings
        self.placeholders = placeholders

    def fit(self, X, y=None):
        self.fitted_ = True
        return self

    def transform(self, X):
        missing = [c for c in [*self.numeric, *self.categorical] if c not in X.columns]
        if missing:
            raise ValueError(f"The data is missing these columns: {missing}")
        X = clean_values(X, self.spellings, self.placeholders)
        out = {}
        for column in self.numeric:
            out[column] = pd.to_numeric(X[column], errors="coerce").astype(float)
        for column in self.categorical:
            values = X[column].astype(object)
            out[column] = values.where(values.isna(), values.astype(str)).where(values.notna(), np.nan)
        for top, bottom in self.ratios:
            # +1 avoids dividing by zero for brand-new customers, empty counts and so on.
            out[f"{top} per {bottom}"] = out[top] / (out[bottom].abs() + 1)
        return pd.DataFrame(out, index=X.index)


def model_choices(task):
    """Candidate models, simplest first."""
    if task == "regression":
        return {
            "baseline": DummyRegressor(strategy="mean"),
            "linear": Ridge(),
            "random_forest": RandomForestRegressor(n_estimators=200, min_samples_leaf=3, random_state=SEED),
            "gradient_boosting": HistGradientBoostingRegressor(learning_rate=0.05, max_iter=200, random_state=SEED),
        }
    return {
        "baseline": DummyClassifier(strategy="prior"),
        "linear": LogisticRegression(max_iter=2000),
        "random_forest": RandomForestClassifier(n_estimators=200, min_samples_leaf=3, random_state=SEED),
        "gradient_boosting": HistGradientBoostingClassifier(learning_rate=0.05, max_iter=200, random_state=SEED),
    }


def build(task, config, model_name):
    """Build an unfitted pipeline from the recorded decisions."""
    numeric = list(config["numeric"])
    categorical = list(config["categorical"])
    ratios = [tuple(r) for r in config.get("ratios", [])]
    ratio_names = [f"{top} per {bottom}" for top, bottom in ratios]

    number_steps = [("impute", SimpleImputer(strategy=config.get("numeric_impute", "median")))]
    if config.get("scale", True):
        number_steps.append(("scale", StandardScaler()))

    if config.get("categorical_impute") == "label_missing":
        fill = SimpleImputer(strategy="constant", fill_value="(missing)")
    else:
        fill = SimpleImputer(strategy="most_frequent")
    category_steps = [("impute", fill), ("encode", OneHotEncoder(handle_unknown="ignore", sparse_output=False))]

    transformers = []
    if numeric or ratio_names:
        transformers.append(("numbers", Pipeline(number_steps), numeric + ratio_names))
    if categorical:
        transformers.append(("categories", Pipeline(category_steps), categorical))

    return Pipeline([
        ("columns", PrepareColumns(numeric, categorical, ratios,
                                   config.get("spellings"), config.get("placeholders"))),
        ("prepare", ColumnTransformer(transformers)),
        ("model", model_choices(task)[model_name]),
    ])
