"""
Stages for forecasting a number over time.

The rules that keep a forecast honest are different from ordinary prediction: rows must be
kept in time order, the test set is the most recent stretch (never a random sample), and a
model must beat simply repeating the past.
"""

import numpy as np
import pandas as pd

from mlos.guided import report, timeseries
from mlos.guided.pipeline import date_columns
from mlos.guided.project import Decision, Option, Outcome, Quiz, Step
from mlos.guided.stages import NAMES, VERDICTS, column_options, is_number, options
from mlos.guided.unsupervised import lines

HORIZONS = {"1": "1 step ahead", "3": "3 steps ahead", "7": "7 steps ahead", "12": "12 steps ahead", "24": "24 steps ahead",
            "30": "30 steps ahead"}


def series_of(project):
    """The tidy time series built from the decisions made so far."""
    values = project.values
    return timeseries.tidy_series(project.data, values["date"], values["target"], values["freq"],
                                  values.get("aggregate", "mean"), values.get("fill", "interpolate"))


def split_point(project, series):
    """Index where the test stretch begins."""
    return len(series) - project.values["test_periods"]


def lag_list(project):
    return [int(lag) for lag in project.values["lags"]]


def factory(project, name):
    values = project.values
    return lambda: timeseries.make(name, values["freq"], values["period"], lag_list(project), values.get("calendar", True))


def unit(project):
    return timeseries.describe_frequency(project.values["freq"])


class ForecastTask:
    key = "task"

    def step(self, project):
        target = project.values["target"]
        frame = project.data
        dates = date_columns(frame.drop(columns=[target]))
        if not dates:
            raise ValueError("Forecasting needs a date column, and none was found. Dates such as 2024-03-15 or 15 Mar 2024 work.")
        first = dates[0]
        when = timeseries.parse_dates(frame[first])
        freq = timeseries.guess_frequency(when.dropna())
        word = timeseries.describe_frequency(freq)
        count = int(when.nunique())
        findings = [f"'{target}' will be forecast from '{first}'. The dates run from {when.min():%Y-%m-%d} to {when.max():%Y-%m-%d} "
                    f"({count} different dates).",
                    f"The data looks like one value per {word}. A natural cycle is {timeseries.season_length(freq)} "
                    f"{word}{'s' if timeseries.season_length(freq) != 1 else ''}."]
        if len(dates) > 1:
            findings.append(f"Other date columns: {', '.join(dates[1:])}.")
        reach = max(1, count // 6)
        horizons = [h for h in HORIZONS if int(h) <= reach] or ["1"]
        recommended = str(timeseries.season_length(freq)) if str(timeseries.season_length(freq)) in horizons else horizons[len(horizons) // 2]
        return Step(
            self.key, "Frame the task and define success",
            "Choose the date column, how far ahead to forecast and how errors are counted.",
            findings,
            [Decision("date", "Which column holds the dates?", "The forecast follows this column in time order.",
                      column_options(dates), first),
             Decision("horizon", f"How many {word}s ahead should the forecast reach?",
                      "Far horizons are always less certain. Choose the distance someone will really plan with: stock for next "
                      "week, staffing for next month.",
                      options(*[(h, HORIZONS[h].replace("steps", word + "s").replace("1 step", f"1 {word}")) for h in horizons]), recommended),
             Decision("error", "How should errors be counted?",
                      "MAE treats every unit of error alike. RMSE punishes large misses much more, useful when one big miss is far worse.",
                      options(("mae", "All errors equally (MAE)"), ("rmse", "Big errors are much worse (RMSE)")), "mae")],
            "A forecast is a prediction about the future from the past. Unlike ordinary prediction, rows have a time order "
            "that must be respected: you may never learn from the future to predict the past.",
        )

    def apply(self, project, choices):
        values = project.values
        target = values["target"]
        column = choices["date"]
        when = timeseries.parse_dates(project.data[column])
        if when.isna().mean() > 0.1:
            raise ValueError(f"More than 10% of the dates in '{column}' could not be read.")
        freq = timeseries.guess_frequency(when.dropna())
        period = timeseries.season_length(freq)
        values.update(task="forecast", date=column, freq=freq, period=period, horizon=int(choices["horizon"]),
                      metric=choices["error"])
        word = unit(project)
        return Outcome(
            [f"Forecast '{target}' {choices['horizon']} {word}(s) ahead, using the dates in '{column}'.",
             f"Data frequency: one value per {word}. Errors counted as {choices['error'].upper()}, in the units of '{target}'."],
            [Quiz("You are forecasting next month's sales. Which is the honest way to test the model?",
                  ["Hide a random 20% of months", "Hide the most recent months and forecast them from earlier ones",
                   "Use every month to train and test"], 1,
                  "Real forecasts only know the past. A random split lets the model learn from months after the ones it predicts.")],
            [("What did you forecast and how far ahead?",
              f"{target}, {choices['horizon']} {word}(s) ahead, judged by {choices['error'].upper()} on the most recent data.")],
        )


class ForecastData:
    key = "data"

    def step(self, project):
        values = project.values
        frame = project.data
        target, date = values["target"], values["date"]
        when = timeseries.parse_dates(frame[date])
        findings = []
        bad = int(when.isna().sum())
        if bad:
            findings.append(f"PROBLEM: {bad} rows have a date that could not be read, and will be ignored.")
        numbers = pd.to_numeric(frame[target], errors="coerce")
        missing = int(numbers.isna().sum())
        if missing:
            findings.append(f"'{target}' is empty or not a number in {missing} rows.")
        repeats = int(when.dropna().duplicated().sum())
        findings.append(f"{repeats} dates appear more than once.")
        tidy = timeseries.tidy_series(frame, date, target, values["freq"], "mean", "interpolate")
        raw = pd.Series(numbers.to_numpy(), index=pd.DatetimeIndex(when)).dropna()
        raw = raw[~raw.index.isna()].resample(values["freq"]).mean()
        gaps = int(raw.isna().sum())
        findings.append(f"{len(tidy)} {unit(project)}s from start to end, of which {gaps} have no value ({gaps / len(tidy):.1%}).")
        findings.append(f"'{target}' ranges from {tidy.min():g} to {tidy.max():g}, with an average of {tidy.mean():.4g}.")
        if len(tidy) < 30:
            findings.append("WARNING: fewer than 30 points. A forecast from so little history will be very uncertain.")
        outliers = int(((tidy - tidy.median()).abs() > 6 * 1.4826 * ((tidy - tidy.median()).abs().median() or tidy.std() or 1)).sum())
        if outliers:
            findings.append(f"{outliers} value(s) are far from the rest. Check whether they are real spikes or mistakes.")
        return Step(
            self.key, "Understand the data",
            "Check the time series for repeated dates, gaps and spikes before trusting it.",
            findings,
            [Decision("aggregate", "How should several values on the same date be combined?",
                      "Models want exactly one value per period. Averaging suits rates and prices; adding up suits counts "
                      "and sales.",
                      options(("mean", "Average them"), ("sum", "Add them up"), ("last", "Keep the last one")),
                      "sum" if any(w in target.lower() for w in ("sales", "count", "orders", "visits", "units", "revenue")) else "mean"),
             Decision("fill", "How should periods with no value be filled?",
                      "A gap hides real information, but models cannot read empty cells. Joining the neighbours with a straight "
                      "line is usually safest; copying the last value suits things that only change when something happens.",
                      options(("interpolate", "Draw a straight line between neighbours"), ("ffill", "Repeat the last known value")),
                      "interpolate")],
            "Time series break in particular ways: missing days, duplicated timestamps, sudden jumps from a change in how "
            "things were counted. Plotting the series and reading it is part of the work.",
        )

    def apply(self, project, choices):
        values = project.values
        values.update(aggregate=choices["aggregate"], fill=choices["fill"])
        series = series_of(project)
        if series.isna().any() or len(series) < 20:
            raise ValueError(f"Only {len(series)} usable periods were found. At least 20 are needed to forecast.")
        values["periods"] = int(len(series))
        return Outcome(
            [f"{len(series)} {unit(project)}s in order, from {series.index[0]:%Y-%m-%d} to {series.index[-1]:%Y-%m-%d}.",
             f"Repeated dates are combined by '{choices['aggregate']}'; gaps are filled by '{choices['fill']}'."],
            [Quiz("A shop has no sales recorded on Sundays because it is closed. How should those days be treated?",
                  ["Fill them by drawing a line between Saturday and Monday", "As zero sales (closed), or leave Sundays out of the series, not guessed",
                   "Delete all Sundays and Mondays"], 1,
                  "Interpolating would invent sales on days the shop was shut. A missing value can mean zero, unknown or not applicable.")],
            [("How did you prepare the time series?",
              f"Put it in time order, combined repeated dates by {choices['aggregate']}, and filled gaps by {choices['fill']}.")],
        )


class ForecastSplit:
    key = "split"

    def step(self, project):
        values = project.values
        series = series_of(project)
        h = values["horizon"]
        word = unit(project)
        n = len(series)
        windows = [w for w in (1, 2, 3) if n - w * h >= max(20, 2 * values["period"])]
        if not windows:
            raise ValueError(f"The series has {n} {word}s, too few to hold back a forecast {h} {word}s long and still learn. "
                             "Choose a shorter horizon or use more data.")
        findings = [f"There are {n} {word}s in time order.",
                    "The split is by time: the model learns from the past and is tested on the most recent stretch. Rows are never shuffled."]
        return Step(
            self.key, "Set aside a test set",
            "Lock the most recent stretch away before learning anything.",
            findings,
            [Decision("windows", f"How many forecasts of {h} {word}(s) should the final test contain?",
                      "More test windows give a more reliable score, but leave less history to learn from. Each window is "
                      "forecast from the data just before it, as it would be in real life.",
                      options(*[(str(w), f"{w} window{'s' if w > 1 else ''} ({w * h} {word}s)") for w in windows]),
                      str(windows[min(1, len(windows) - 1)]))],
            "While building, we use rolling forecasts inside the training data: pretend it is an earlier date, forecast "
            "ahead, check, then move forward. That is time-series cross-validation, and it never looks into the future.",
        )

    def apply(self, project, choices):
        values = project.values
        series = series_of(project)
        periods = int(choices["windows"]) * values["horizon"]
        values["test_periods"] = periods
        values["test_start"] = str(series.index[len(series) - periods].date())
        word = unit(project)
        return Outcome(
            [f"{len(series) - periods} {word}s for training, the last {periods} locked away for the final test "
             f"(from {values['test_start']}).",
             "The test is a set of rolling forecasts, each made from the data just before it."],
            [Quiz("Why is shuffling the rows before splitting wrong for a forecast?",
                  ["It slows down training", "The model would learn from the future to predict the past",
                   "Shuffled data has no dates"], 1,
                  "Neighbouring days are alike. If tomorrow is in training, predicting today is nearly cheating.")],
            [("How did you validate the forecast?",
              f"Held back the most recent {periods} {word}s and tested with rolling forecasts of {values['horizon']} {word}s; "
              "inside the training data I used rolling-origin cross-validation.")],
        )


class ForecastFeatures:
    key = "features"

    def step(self, project):
        values = project.values
        series = series_of(project)
        train = series.iloc[:split_point(project, series)]
        lags, acf = timeseries.suggest_lags(train, values["period"])
        word = unit(project)
        findings = [f"How much each {word} resembles the one some steps earlier (steps: correlation): " + ", ".join(
            f"{k}: {acf[k]:+.2f}" for k in sorted(acf)[:min(len(acf), 8)])]
        reach = max(acf)
        strong = [k for k in acf if abs(acf[k]) > 2 / np.sqrt(len(train))]
        findings.append(f"Steps that stand out: {', '.join(map(str, sorted(strong))) or 'none'} (beyond what chance would give "
                        f"for {len(train)} points).")
        period = values["period"]
        if period > 1 and period <= reach:
            findings.append(f"A repeating cycle of {period} {word}s would show as a strong correlation at step {period}: "
                            f"{acf.get(period, 0):+.2f}.")
        calendar = period > 1
        options_ = sorted({*lags, 1, 2, 3, *( [period] if period <= reach else [])})
        return Step(
            self.key, "Engineer features",
            "Choose which past values and calendar signals the model may use.",
            findings,
            [Decision("lags", "Which past values should the model look at?",
                      "Each lag is the value that many steps ago. The ones that correlate most with the present carry the most "
                      "information. Too many weak lags add noise.",
                      [Option(str(k), f"{k} {word}{'s' if k != 1 else ''} ago") for k in options_], [str(k) for k in lags], multiple=True),
             Decision("calendar", "Should the model know the time of year, week or day?",
                      "Calendar signals let it learn patterns such as busy Fridays or December peaks, if there are any.",
                      options(("yes", "Yes, add calendar signals"), ("no", "No, only past values")),
                      "yes" if calendar else "no")],
            "A feature for a forecast is something known at the time of the forecast: recent values, their averages, and the "
            "calendar. 'Autocorrelation' measures how much a series resembles itself some steps back.",
        )

    def apply(self, project, choices):
        values = project.values
        lags = sorted(int(k) for k in choices["lags"]) or [1]
        values.update(lags=lags, calendar=choices["calendar"] == "yes")
        return Outcome(
            [f"The model will look at the value(s) {', '.join(map(str, lags))} step(s) back"
             + (" and the calendar." if values["calendar"] else ".")],
            [Quiz("Which of these is a valid feature for forecasting tomorrow's sales?",
                  ["Tomorrow's temperature measured tomorrow", "Today's sales and the day of the week",
                   "The average of the whole year including the days after tomorrow"], 1,
                  "Only information available when the forecast is made can be used. Tomorrow's weather must itself be forecast.")],
            [("What inputs does your forecasting model use?",
              f"Its own past values at steps {', '.join(map(str, lags))}" + (", plus calendar signals" if values["calendar"] else "")
              + ", chosen from where the autocorrelation was strongest.")],
        )


def rolling_score(project, name, train, folds):
    """Mean error and its spread, from rolling forecasts made at the end of the training data."""
    h = project.values["horizon"]
    start = len(train) - folds * h
    made = timeseries.rolling_forecasts(train, factory(project, name), h, start)
    actual = train.iloc[start:]
    error = (actual - made).to_numpy()
    metric = project.values["metric"]
    per = [np.abs(error[i:i + h]).mean() if metric == "mae" else np.sqrt((error[i:i + h] ** 2).mean())
           for i in range(0, len(error), h)]
    overall = np.abs(error).mean() if metric == "mae" else float(np.sqrt((error ** 2).mean()))
    return float(overall), float(np.std(per))


class ForecastModel:
    key = "model"

    def step(self, project):
        values = project.values
        series = series_of(project)
        train = series.iloc[:split_point(project, series)]
        h = values["horizon"]
        folds = max(1, min(3, (len(train) - max(20, 2 * values["period"])) // h))
        names = [n for n in timeseries.MODELS if n != "seasonal_naive" or values["period"] > 1]
        results = {name: rolling_score(project, name, train, folds) for name in names}
        values["scores"] = {n: list(v) for n, v in results.items()}
        ranked = sorted(results, key=lambda n: results[n][0])
        best = ranked[0]
        baselines = [n for n in ("naive", "seasonal_naive") if n in results]
        baseline = min(baselines, key=lambda n: results[n][0])
        recommended = best
        simple_order = ["naive", "seasonal_naive", "linear", "gradient_boosting"]
        for name in simple_order:  # the simplest model within the noise of the best
            if name in results and results[name][0] - results[best][0] <= results[best][1] / 2:
                recommended = name
                break
        metric = values["metric"].upper()
        findings = [f"{NAMES[n]}: {results[n][0]:.4g} (± {results[n][1]:.2g})" for n in ranked]
        findings.insert(0, f"{metric} of rolling {h}-step forecasts, made from {folds} different points at the end of the training data (lower is better):")
        if best in baselines:
            findings.append("WARNING: no learned model beats simply repeating the past. The series may be too noisy, too short, "
                            "or already well described by its own cycle.")
        elif results[best][0] > 0.95 * results[baseline][0]:
            findings.append("WARNING: the best model beats the simple baseline by less than 5%. That is a small gain for the added complexity.")
        why = (f"{NAMES[recommended]} is within the noise of the best score and is simpler to explain."
               if recommended != best else f"{NAMES[recommended]} has the lowest error.")
        values["plots"] = {}
        return Step(
            self.key, "Train and compare models",
            f"Compare on rolling {h}-step forecasts, using training data only.",
            findings,
            [Decision("model", "Which model do you want to keep?", why,
                      options(*[(n, NAMES[n]) for n in ranked]), recommended)],
            "The naive forecast repeats the last value; the seasonal naive repeats the last cycle. They are surprisingly hard to "
            "beat, which is why they are the baselines. A linear model learns the next value from recent ones and can continue a "
            "trend. Gradient boosting can learn curves but cannot extrapolate beyond the levels it has seen.",
        )

    def apply(self, project, choices):
        name = choices["model"]
        project.values["model"] = name
        scores = project.values["scores"]
        return Outcome(
            [f"Chosen: {NAMES[name]}. Error in rolling forecasts: {scores[name][0]:.4g}.",
             "All models: " + ", ".join(f"{NAMES[n]} {s[0]:.4g}" for n, s in scores.items()) + "."],
            [Quiz("Your model's forecast error is 8%. The 'repeat last week' forecast gets 7.5%. What should you do?",
                  ["Ship the model: 8% is low", "Prefer the simple forecast, or find out what the model is missing",
                   "Add more features until it wins"], 1,
                  "A forecast is only worth its complexity if it beats the simple ones.")],
            [("Which forecasting models did you try and why did you pick this one?",
              "; ".join(f"{NAMES[n]} {s[0]:.4g}" for n, s in scores.items()) + f". Chose {NAMES[name]}.")],
        )


class ForecastEvaluate:
    key = "evaluate"

    def step(self, project):
        values = project.values
        findings = [f"The model will be tested on the last {values['test_periods']} {unit(project)}s with rolling forecasts "
                    f"of {values['horizon']} step(s), each made from the data just before it.",
                    "Then it is refit on all the data to forecast the future."]
        if project.state["test_looks"]:
            findings.append(f"WARNING: the test stretch has already been used {project.state['test_looks']} time(s). "
                            "Changing the model after seeing it makes the test score optimistic.")
        return Step(
            self.key, "Evaluate on the test set",
            "Take the final exam, once, and look at the forecast next to what really happened.",
            findings, [],
            "MASE divides the error by the error of a naive forecast on the training data: below 1 beats naive, above 1 is worse. "
            "MAPE is the average percentage error, easy to explain but undefined when a true value is zero.",
        )

    def apply(self, project, choices):
        values = project.values
        series = series_of(project)
        cut = split_point(project, series)
        train, test = series.iloc[:cut], series.iloc[cut:]
        h, period, name = values["horizon"], values["period"], values["model"]
        made = timeseries.rolling_forecasts(series, factory(project, name), h, cut)
        metrics = timeseries.accuracy(test, made, train, period)
        base_name = "seasonal_naive" if period > 1 else "naive"
        base = timeseries.accuracy(test, timeseries.rolling_forecasts(series, factory(project, base_name), h, cut), train, period)
        main = values["metric"]
        word = unit(project)
        level = float(np.abs(test).mean()) or 1.0
        done = ["Test results: " + ", ".join(f"{k} {v:.3f}" for k, v in metrics.items()),
                f"A typical forecast is off by about {metrics['mae']:.4g}, which is {metrics['mae'] / level:.1%} of the average level.",
                f"The simple baseline ({NAMES[base_name]}) scores {main.upper()} {base[main]:.4g}; your model {metrics[main]:.4g}."]
        if metrics["mase"] >= 1:
            done.append("WARNING: MASE is 1 or more, so on the test stretch the model did no better than a naive forecast.")
        cv = values["scores"][name][0]
        done.append(f"{main}: {cv:.3f} in rolling validation, {metrics[main]:.3f} on the test set.")
        values["metrics"] = {k: float(v) for k, v in metrics.items()}
        values["importance"] = []
        final = factory(project, name)().fit(series)
        future = final.forecast(h)
        offset = pd.tseries.frequencies.to_offset(values["freq"])
        dates = pd.date_range(series.index[-1] + offset, periods=h, freq=values["freq"])
        errors = (test - made).to_numpy()
        low, high = np.quantile(errors, 0.1), np.quantile(errors, 0.9)
        table = pd.DataFrame({values["date"]: dates, f"{values['target']}_forecast": future.round(4),
                              "rough_low": (future + low).round(4), "rough_high": (future + high).round(4)})
        keep = min(len(series), 120)
        shown = list(series.index[-keep:]) + list(dates)
        actual = list(series.iloc[-keep:]) + [None] * h
        on_test = {d: v for d, v in made.items()}
        test_line = [on_test.get(d) for d in series.index[-keep:]] + [None] * h
        future_line = [None] * (keep - 1) + [float(series.iloc[-1])] + list(future)
        values["plots"] = {**values.get("plots", {}), "evaluate": lines(
            [d.strftime("%Y-%m-%d") for d in shown],
            [("Actual", actual, "solid"), ("Forecast on test stretch", test_line, "dashed"), ("Forecast of the future", future_line, "dotted")],
            "What really happened, how the model forecast the test stretch, and the forecast beyond the data",
            marker=int(max(0, keep - len(test))))}
        values["future"] = [[d.strftime("%Y-%m-%d"), float(v)] for d, v in zip(dates, future)]
        values["error_band"] = [float(low), float(high)]
        project.state["test_looks"] += 1
        report.save_model(project, final)
        report.save_results(project, table)
        interview = [("How well did the forecast perform?", " ".join(done[:3])),
                     ("How do you know the forecast is any good?",
                      "It beat (or failed to beat) a naive forecast on a stretch of the most recent data that it never saw, "
                      "measured with rolling forecasts so each was made only from earlier data.")]
        done.append(f"Next {h} {word}(s): " + ", ".join(f"{d:%Y-%m-%d} -> {v:.4g}" for d, v in zip(dates[:4], future[:4]))
                    + (" …" if h > 4 else "") + f" (rough range from test errors: {low:+.3g} to {high:+.3g}).")
        quiz = Quiz("Cross-validation was much better than the test score. What is the most likely reason?",
                    ["Overfitting to choices made on the training data, or the recent period differs from the past",
                     "The test set is too easy", "The metric is broken"], 0,
                    "Series change over time. Check for a shift in level or pattern, and how many options were tried.")
        return Outcome(done, [quiz], interview)


class ForecastRecommend:
    key = "recommend"

    def step(self, project):
        values = project.values
        metrics = values["metrics"]
        word = unit(project)
        findings = [f"Typical error {metrics['mae']:.4g} (MAE), {metrics['mase']:.2f} times the error of a naive forecast (MASE; "
                    "below 1 is better than naive).",
                    "Forecast: " + ", ".join(f"{d} -> {v:.4g}" for d, v in values["future"][:4]) + (" …" if len(values["future"]) > 4 else "")]
        low, high = values["error_band"]
        findings.append(f"A rough range around each forecast, from the test errors, is {low:+.3g} to {high:+.3g}.")
        findings.append(f"Forecasts far from the data are less certain. Replace this one with a fresh forecast as new {word}s arrive.")
        return Step(
            self.key, "Explain and recommend",
            "Turn the forecast into something a planner can use.",
            findings,
            [Decision("verdict", "What would you recommend?",
                      "A forecast earns trust by being checked against what then happens. Track it.",
                      options(*VERDICTS.items()), "trial")],
            "A forecast is a range of plausible futures, not a promise. Events the past has never seen, such as a policy change, "
            "a pandemic or a new competitor, are invisible to any model built on history.",
        )

    def apply(self, project, choices):
        project.values["verdict"] = choices["verdict"]
        outcome = Outcome(
            ["Written: report.docx, interview_notes.docx, results.csv (the forecast) and a script that refits your model.",
             f"Your recommendation: {VERDICTS[choices['verdict']]}."],
            [Quiz("A sudden event never seen in your data changes demand. What happens to your forecast?",
                  ["It adapts automatically", "It misses the change, because it only knows the past", "It becomes more accurate"], 1,
                  "A model built on history cannot foresee what history never contained. Track forecast errors and refit.")],
            [("What did you recommend and what are the limits?",
              f"Recommendation: {choices['verdict']}. Limits: the forecast assumes the future resembles the past, uses only the "
              "series itself (no outside factors), one dataset, and light model tuning.")],
        )
        report.export(project, outcome)
        return outcome
