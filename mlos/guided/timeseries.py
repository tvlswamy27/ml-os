"""
Forecasting: tidy a time series, then forecast it with a few simple, honest models.

This file depends only on numpy, pandas and scikit-learn. A copy is exported with each
forecasting project so it can be read and rerun on its own.
"""

import warnings

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge

SEED = 42
MODELS = ("naive", "seasonal_naive", "linear", "gradient_boosting")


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


def guess_frequency(dates):
    """A pandas frequency code ('D', 'W-SUN', 'MS', ...) for how often the dates occur."""
    dates = pd.DatetimeIndex(dates).dropna().sort_values().unique()
    if len(dates) >= 3:
        found = pd.infer_freq(dates)
        if found:
            return found
    days = pd.Series(dates).diff().dropna().median() / pd.Timedelta(days=1)
    for limit, code in ((0.04, "min"), (0.9, "h"), (1.5, "D"), (8, "W"), (40, "MS"), (120, "QS")):
        if days < limit:
            return code
    return "YS"


def frequency_name(freq):
    return type(pd.tseries.frequencies.to_offset(freq)).__name__


def season_length(freq):
    """How many steps make one natural cycle (7 for daily data, 12 for monthly, ...)."""
    name = frequency_name(freq)
    for start, period in (("Minute", 60), ("Hour", 24), ("BusinessDay", 5), ("Day", 7), ("Week", 52),
                          ("Month", 12), ("Quarter", 4)):
        if name.startswith(start):
            return period
    return 1


def describe_frequency(freq):
    name = frequency_name(freq)
    for start, word in (("Minute", "minute"), ("Hour", "hour"), ("BusinessDay", "business day"), ("Day", "day"),
                        ("Week", "week"), ("Month", "month"), ("Quarter", "quarter"), ("Year", "year")):
        if name.startswith(start):
            return word
    return "period"


def tidy_series(frame, date_column, target, freq, aggregate="mean", fill="interpolate"):
    """One value per period, in time order, with repeated dates combined and gaps filled."""
    data = pd.DataFrame({"y": pd.to_numeric(frame[target], errors="coerce").to_numpy()},
                        index=pd.DatetimeIndex(parse_dates(frame[date_column])))
    data = data[~data.index.isna()]
    grouped = data["y"].sort_index().resample(freq)
    series = {"mean": grouped.mean, "sum": lambda: grouped.sum(min_count=1), "last": grouped.last}[aggregate]()
    if fill == "ffill":
        series = series.ffill().bfill()
    else:
        series = series.interpolate(limit_direction="both")
    return series.astype(float)


def calendar_features(index, freq):
    """Smooth repeating signals (hour, weekday, month) for the dates in `index`, as sine and cosine."""
    name = frequency_name(freq)
    columns = []

    def cycle(values, length):
        angle = 2 * np.pi * np.asarray(values, dtype=float) / length
        columns.extend([np.sin(angle), np.cos(angle)])

    if name.startswith(("Minute", "Hour")):
        cycle(index.hour, 24)
    if name.startswith(("Minute", "Hour", "Day", "BusinessDay")):
        cycle(index.weekday, 7)
    if name.startswith(("Hour", "Day", "BusinessDay", "Week", "Month", "Quarter")):
        cycle(index.month - 1, 12)
    return np.column_stack(columns) if columns else np.zeros((len(index), 0))


def suggest_lags(series, period):
    """Past steps that carry the most information about the next one (by autocorrelation)."""
    y = series.to_numpy(float)
    y = y - y.mean()
    n = len(y)
    reach = max(1, min(max(2 * period, 14), n // 4))
    denominator = float((y ** 2).sum()) or 1.0
    acf = {lag: float((y[lag:] * y[:-lag]).sum()) / denominator for lag in range(1, reach + 1)}
    bar = 2 / np.sqrt(n)
    strong = sorted((lag for lag, value in acf.items() if abs(value) > bar), key=lambda lag: -abs(acf[lag]))[:4]
    return sorted({1, *strong}), acf


class Naive:
    """Tomorrow will look like today."""

    def fit(self, series):
        self.last_ = float(series.iloc[-1])
        return self

    def forecast(self, steps):
        return np.full(steps, self.last_)


class SeasonalNaive:
    """The next cycle will repeat the last one."""

    def __init__(self, period=1):
        self.period = period

    def fit(self, series):
        self.cycle_ = series.to_numpy(float)[-max(1, min(self.period, len(series))):]
        return self

    def forecast(self, steps):
        return np.resize(self.cycle_, steps)


class LagModel:
    """Learns the next value from the last few values (and the calendar), then forecasts one step at a time."""

    def __init__(self, kind="linear", lags=(1, 2, 3), freq="D", calendar=True):
        self.kind = kind
        self.lags = lags
        self.freq = freq
        self.calendar = calendar

    def _row(self, history, step_index, calendar_row, position):
        row = [history[-lag] for lag in self.lags] + list(calendar_row)
        if self.kind == "linear":
            row.append(position)  # lets a straight-line trend continue
        return row

    def fit(self, series):
        y = series.to_numpy(float)
        self.lags_ = sorted({lag for lag in self.lags if lag < max(2, len(y) // 3)}) or [1]
        self.lags = tuple(self.lags_)
        self.mean_, self.scale_ = float(y.mean()), float(y.std()) or 1.0
        z = (y - self.mean_) / self.scale_
        self.n_ = len(z)
        self.last_date_ = series.index[-1]
        calendar = calendar_features(series.index, self.freq) if self.calendar else np.zeros((len(z), 0))
        start = max(self.lags)
        rows = [self._row(z[:t], t, calendar[t], t / self.n_) for t in range(start, len(z))]
        if self.kind == "linear":
            self.model_ = Ridge(alpha=1.0)
        else:
            self.model_ = HistGradientBoostingRegressor(learning_rate=0.05, max_iter=200, random_state=SEED)
        self.model_.fit(np.array(rows), z[start:])
        self.history_ = list(z)
        return self

    def forecast(self, steps):
        offset = pd.tseries.frequencies.to_offset(self.freq)
        future = pd.date_range(self.last_date_ + offset, periods=steps, freq=self.freq)
        calendar = calendar_features(future, self.freq) if self.calendar else np.zeros((steps, 0))
        history = list(self.history_)
        out = []
        for i in range(steps):
            row = self._row(history, i, calendar[i], (self.n_ + i) / self.n_)
            value = float(self.model_.predict(np.array([row]))[0])
            history.append(value)
            out.append(value)
        return np.array(out) * self.scale_ + self.mean_


def make(name, freq, period, lags=(1, 2, 3), calendar=True):
    if name == "naive":
        return Naive()
    if name == "seasonal_naive":
        return SeasonalNaive(period)
    if name in ("linear", "gradient_boosting"):
        return LagModel(name, tuple(lags), freq, calendar)
    raise ValueError(f"Unknown forecasting model '{name}'")


def rolling_forecasts(series, factory, horizon, start):
    """
    Pretend to forecast from several points in the past: fit on everything before the point,
    forecast the next `horizon` values, then move on. Returns forecasts for series[start:].
    """
    out = np.full(len(series) - start, np.nan)
    origin = start
    while origin < len(series):
        steps = min(horizon, len(series) - origin)
        out[origin - start:origin - start + steps] = factory().fit(series.iloc[:origin]).forecast(steps)
        origin += steps
    return pd.Series(out, index=series.index[start:])


def accuracy(actual, predicted, history, period):
    """MAE and RMSE in the data's units, MASE against a naive forecast, and MAPE when no actual is zero."""
    actual, predicted = np.asarray(actual, float), np.asarray(predicted, float)
    error = actual - predicted
    history = np.asarray(history, float)
    lag = period if 1 < period < len(history) else 1
    scale = float(np.abs(history[lag:] - history[:-lag]).mean()) or 1.0
    result = {"mae": float(np.abs(error).mean()), "rmse": float(np.sqrt((error ** 2).mean()))}
    result["mase"] = result["mae"] / scale
    if (actual != 0).all():
        result["mape"] = float(np.abs(error / actual).mean())
    return result
