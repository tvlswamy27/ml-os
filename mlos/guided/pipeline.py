"""
The model pipeline: every step that learns from data lives inside one sklearn
Pipeline, so what is cross-validated is exactly what is saved and used.

This file depends only on numpy, pandas and scikit-learn. A copy is exported
with each project so it can be read and rerun on its own.
"""

import re
import warnings

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.cluster import AgglomerativeClustering, KMeans
from sklearn.compose import ColumnTransformer
from sklearn.decomposition import PCA
from sklearn.dummy import DummyClassifier, DummyRegressor
from sklearn.ensemble import (
    HistGradientBoostingClassifier,
    HistGradientBoostingRegressor,
    IsolationForest,
    RandomForestClassifier,
    RandomForestRegressor,
)
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import pairwise_distances_argmin
from sklearn.mixture import GaussianMixture
from sklearn.neighbors import LocalOutlierFactor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

SEED = 42
NONE = "__none__"  # the "no answer column" choice
DATE_PARTS = ("year", "month", "weekday")

_DATE_LOOKS = re.compile(
    r"^\s*(\d{1,4}[-/.]\d{1,2}[-/.]\d{1,4}([ T]\d{1,2}:\d{2}.*)?"
    r"|\d{4}[-/]\d{1,2}"
    r"|\d{1,2}[ -][A-Za-z]{3,9}[ -]\d{2,4}"
    r"|[A-Za-z]{3,9} \d{1,2},? \d{4})\s*$"
)


def parse_dates(series):
    """
    Dates as datetimes; anything unreadable becomes NaT. For 03/04/2021 the order is worked out from the
    data: a first part above 12 means day first, a second part above 12 means month first, and when
    both are ambiguous the reading that keeps the file in time order, with evenly spaced dates, wins.
    """
    series = pd.Series(series)
    parts = series.dropna().astype(str).str.extract(r"^\s*(\d{1,2})[/.-](\d{1,2})[/.-]\d{2,4}")
    dayfirst = False
    if len(parts) and parts.notna().all(axis=None):
        first, second = pd.to_numeric(parts[0]), pd.to_numeric(parts[1])
        if first.max() > 12:
            dayfirst = True
        elif second.max() <= 12:
            def untidiness(day_first):
                """(steps backwards in time, irregularity of the gaps). Lower is the more believable reading."""
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    when = pd.to_datetime(series, errors="coerce", dayfirst=day_first)
                gaps = when.dropna().diff().dropna() / pd.Timedelta(days=1)
                forward = gaps[gaps > 0]
                spread = float(forward.std() / forward.mean()) if len(forward) > 1 and forward.mean() else 0.0
                return int((gaps < 0).sum()), round(spread, 6)

            dayfirst = untidiness(True) < untidiness(False)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return pd.to_datetime(series, errors="coerce", dayfirst=dayfirst)


def is_numeric(series):
    return pd.api.types.is_numeric_dtype(series) and not pd.api.types.is_bool_dtype(series)


def date_columns(frame):
    """Text columns that hold dates (nine in ten of the values look like one)."""
    found = []
    for column in frame.columns:
        series = frame[column]
        if is_numeric(series) or pd.api.types.is_bool_dtype(series):
            continue
        sample = series.dropna().astype(str).head(200)
        if len(sample) >= 10 and sample.str.match(_DATE_LOOKS).mean() >= 0.9:
            found.append(column)
    return found


def text_columns(frame):
    """Free-text columns: sentences, not categories (several words per value, mostly unique)."""
    found = []
    dates = set(date_columns(frame))
    for column in frame.columns:
        series = frame[column]
        if is_numeric(series) or column in dates:
            continue
        values = series.dropna().astype(str)
        if len(values) >= 20 and values.str.split().str.len().mean() >= 4 and values.nunique() > 0.5 * len(values):
            found.append(column)
    return found


def date_names(column):
    return [f"{column} ({part})" for part in DATE_PARTS]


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
    """Select the input columns, clean their values, fix types, split dates and add ratio features."""

    def __init__(self, numeric=(), categorical=(), ratios=(), spellings=None, placeholders=None, dates=(), texts=()):
        self.numeric = numeric
        self.categorical = categorical
        self.ratios = ratios
        self.spellings = spellings
        self.placeholders = placeholders
        self.dates = dates
        self.texts = texts

    def fit(self, X, y=None):
        self.fitted_ = True
        return self

    def transform(self, X):
        needed = [*self.numeric, *self.categorical, *self.dates, *self.texts]
        missing = [c for c in needed if c not in X.columns]
        if missing:
            raise ValueError(f"The data is missing these columns: {missing}")
        X = clean_values(X, self.spellings, self.placeholders)
        out = {}
        for column in self.numeric:
            out[column] = pd.to_numeric(X[column], errors="coerce").astype(float)
        for column in self.categorical:
            values = X[column].astype(object)
            out[column] = values.where(values.isna(), values.astype(str)).where(values.notna(), np.nan)
        for column in self.dates:
            when = parse_dates(X[column])
            out[f"{column} (year)"] = when.dt.year.astype(float)
            out[f"{column} (month)"] = when.dt.month.astype(float)
            out[f"{column} (weekday)"] = when.dt.weekday.astype(float)
        for column in self.texts:
            out[column] = X[column].fillna("").astype(str)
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


def preprocessor(config):
    """Everything before the model: choose columns, clean, fill gaps, scale, encode. Unfitted."""
    numeric = list(config["numeric"])
    categorical = list(config["categorical"])
    dates = list(config.get("dates", []))
    texts = list(config.get("texts", []))
    ratios = [tuple(r) for r in config.get("ratios", [])]
    number_names = numeric + [name for column in dates for name in date_names(column)]
    number_names += [f"{top} per {bottom}" for top, bottom in ratios]

    number_steps = [("impute", SimpleImputer(strategy=config.get("numeric_impute", "median")))]
    if config.get("scale", True):
        number_steps.append(("scale", StandardScaler()))

    if config.get("categorical_impute") == "label_missing":
        fill = SimpleImputer(strategy="constant", fill_value="(missing)")
    else:
        fill = SimpleImputer(strategy="most_frequent")
    category_steps = [("impute", fill), ("encode", OneHotEncoder(handle_unknown="ignore", sparse_output=False))]

    transformers = []
    if number_names:
        transformers.append(("numbers", Pipeline(number_steps), number_names))
    if categorical:
        transformers.append(("categories", Pipeline(category_steps), categorical))
    for i, column in enumerate(texts):
        transformers.append((f"text{i}", TfidfVectorizer(max_features=150, min_df=1), column))

    return Pipeline([
        ("columns", PrepareColumns(numeric, categorical, ratios, config.get("spellings"),
                                   config.get("placeholders"), dates, texts)),
        # Dense output: some models (gradient boosting) cannot read sparse input.
        ("prepare", ColumnTransformer(transformers, sparse_threshold=0)),
    ])


def attach(prepared, estimator):
    return Pipeline([*prepared.steps, ("model", estimator)])


def build(task, config, model_name):
    """Build an unfitted pipeline from the recorded decisions."""
    return attach(preprocessor(config), model_choices(task)[model_name])


# ---------------------------------------------------------------------------------------------
# Problems with no answer column
# ---------------------------------------------------------------------------------------------

CLUSTERERS = ("kmeans", "gmm", "agglomerative")
DETECTORS = ("zscore", "isolation_forest", "lof")


class Grouper(BaseEstimator):
    """
    Finds k groups. Every method can also place new rows: the hierarchical one by the nearest
    group centre. Groups are numbered from the largest, so 'Group 1' is the biggest.
    """

    def __init__(self, method="kmeans", k=3, seed=SEED):
        self.method = method
        self.k = k
        self.seed = seed

    def _raw(self, X):
        X = np.asarray(X, dtype=float)
        if self.method == "agglomerative":
            return pairwise_distances_argmin(X, self.centers_)
        return self.model_.predict(X)

    def fit(self, X, y=None):
        X = np.asarray(X, dtype=float)
        if self.method == "kmeans":
            self.model_ = KMeans(self.k, n_init=10, random_state=self.seed).fit(X)
        elif self.method == "gmm":
            self.model_ = GaussianMixture(self.k, covariance_type="diag", n_init=2, random_state=self.seed).fit(X)
        elif self.method == "agglomerative":
            rows = np.arange(len(X))
            if len(X) > 4000:  # the method needs a distance for every pair of rows
                rows = np.random.default_rng(self.seed).choice(len(X), 4000, replace=False)
            labels = AgglomerativeClustering(self.k, linkage="ward").fit_predict(X[rows])
            self.centers_ = np.vstack([X[rows][labels == g].mean(axis=0) for g in range(self.k)])
        else:
            raise ValueError(f"Unknown grouping method '{self.method}'")
        raw = self._raw(X)
        order = np.argsort(-np.bincount(raw, minlength=self.k), kind="stable")
        self.rank_ = np.empty(self.k, dtype=int)
        self.rank_[order] = np.arange(self.k)
        self.labels_ = self.rank_[raw]
        return self

    def predict(self, X):
        return self.rank_[self._raw(X)]


class Detector(BaseEstimator):
    """
    Scores how unusual each row is (higher = more unusual) and flags the most unusual `share`
    of the rows it was fitted on. New rows are judged against that same cut-off.
    """

    def __init__(self, method="isolation_forest", share=0.02, seed=SEED):
        self.method = method
        self.share = share
        self.seed = seed

    def fit(self, X, y=None):
        X = np.asarray(X, dtype=float)
        if self.method == "zscore":
            self.model_ = None
            self.train_scores_ = np.abs(X).max(axis=1)
        elif self.method == "isolation_forest":
            self.model_ = IsolationForest(n_estimators=200, random_state=self.seed).fit(X)
            self.train_scores_ = -self.model_.score_samples(X)
        elif self.method == "lof":
            self.model_ = LocalOutlierFactor(n_neighbors=min(20, len(X) - 1), novelty=True).fit(X)
            self.train_scores_ = -self.model_.negative_outlier_factor_
        else:
            raise ValueError(f"Unknown detection method '{self.method}'")
        self.threshold_ = float(np.quantile(self.train_scores_, 1 - self.share))
        return self

    def decision_function(self, X):
        X = np.asarray(X, dtype=float)
        if self.method == "zscore":
            return np.abs(X).max(axis=1)
        return -self.model_.score_samples(X)

    def predict(self, X):
        return (self.decision_function(X) > self.threshold_).astype(int)


def build_unsupervised(goal, config, method, size):
    """Unfitted pipeline for 'cluster', 'anomaly' or 'reduce'. `size` is k, the share, or the component count."""
    estimator = {
        "cluster": lambda: Grouper(method, int(size)),
        "anomaly": lambda: Detector(method, float(size)),
        "reduce": lambda: PCA(int(size), random_state=SEED),
    }[goal]()
    return attach(preprocessor(config), estimator)
