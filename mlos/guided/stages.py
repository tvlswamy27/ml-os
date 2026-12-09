"""
The nine stages of a data science project.

Each stage has `step(project)`, which investigates and recommends, and
`apply(project, choices)`, which acts and explains. Anything learned from the
data after stage 3 uses the training rows only.
"""

import numpy as np
import pandas as pd
from sklearn.inspection import permutation_importance
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    f1_score,
    fbeta_score,
    mean_absolute_error,
    mean_squared_error,
    precision_score,
    r2_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import (
    KFold,
    StratifiedKFold,
    cross_val_predict,
    cross_val_score,
    train_test_split,
)

from mlos.guided import report
from mlos.guided.pipeline import (
    NONE,
    SEED,
    build,
    clean_values,
    date_columns,
    model_choices,
    parse_dates,
    text_columns,
)
from mlos.guided.project import Decision, Option, Outcome, Quiz, Step

NAMES = {
    "baseline": "Baseline (always guesses the same)",
    "linear": "Linear model",
    "random_forest": "Random forest",
    "gradient_boosting": "Gradient boosting",
    "kmeans": "K-means",
    "gmm": "Gaussian mixture",
    "agglomerative": "Hierarchical (Ward)",
    "zscore": "Simple z-score rule",
    "isolation_forest": "Isolation forest",
    "lof": "Local outlier factor",
    "naive": "Naive (repeat the last value)",
    "seasonal_naive": "Seasonal naive (repeat the last cycle)",
    "pca": "Principal components (PCA)",
}

GOALS = {
    "predict": "Predict an answer for each row (a category or a number)",
    "forecast": "Forecast a number over time",
    "cluster": "Find natural groups, such as customer segments",
    "anomaly": "Spot unusual rows, such as fraud or faults",
    "reduce": "Simplify many columns into a few, to understand or plot them",
}
UNSUPERVISED = ("cluster", "anomaly", "reduce")


def goal_of(project):
    return project.values.get("goal", "predict")


def options(*pairs):
    return [Option(value, label) for value, label in pairs]


def column_options(columns):
    return [Option(c, c) for c in columns]


def is_number(series):
    return pd.api.types.is_numeric_dtype(series) and not pd.api.types.is_bool_dtype(series)


def modelling_rows(project):
    """Rows with a known target (all rows when there is none), after the data quality decisions. The index is stable."""
    target = project.values.get("target")
    frame = project.data.dropna(subset=[target]) if target else project.data
    if project.values.get("drop_duplicates"):
        frame = frame.drop_duplicates()
    return clean_values(frame, project.values.get("spellings"), project.values.get("placeholders"))


PLACEHOLDER_CODES = (-9999, -999, -99, -1, 999, 9999, 99999, 999999)


def spelling_variants(series):
    """{lower-case text: most common spelling} when one category is written in several ways."""
    if is_number(series) or series.nunique() > 50:
        return {}
    counts = series.dropna().astype(str).value_counts()  # most common first
    mapping = {}
    for spelling in counts.index:
        mapping.setdefault(spelling.strip().lower(), spelling.strip())
    return mapping if len(mapping) < len(counts) else {}


def placeholder_codes(series):
    """Values such as 9999 that sit far outside everything else and likely mean 'unknown'."""
    if not is_number(series):
        return []
    rest = series[~series.isin(PLACEHOLDER_CODES)].dropna()
    if rest.empty:
        return []
    found = []
    for code in PLACEHOLDER_CODES:
        if not (series == code).any():
            continue
        impossible = code < 0 and rest.min() >= 0
        far_above = code > 0 and code > rest.max() and code > 3 * rest.quantile(0.99)
        if impossible or far_above:
            found.append(code)
    return found


def split_column(frame, target):
    """A column that already says which rows are for training and which for testing."""
    for column in frame.columns:
        if column == target or column.strip().lower() not in ("split", "set", "dataset", "subset", "data_split"):
            continue
        values = set(frame[column].dropna().astype(str).str.strip().str.lower())
        if {"train", "test"} <= values <= {"train", "test", "val", "valid", "validation"}:
            return column
    return None


def input_columns(project, frame):
    """Columns the model may learn from: never the answer, a reference column, or a file's train/test marker."""
    skip = (project.values.get("target"), project.values.get("reference"), project.values.get("split_column"))
    return [c for c in frame.columns if c not in skip]


def target_values(project, frame):
    column = frame[project.values["target"]]
    task = project.values["task"]
    if task == "regression":
        return column.astype(float)
    if task == "binary":
        return (column.astype(str) == project.values["positive"]).astype(int)
    return column.astype(str)


def split_rows(project):
    """(training rows, test rows). Problems with no answer use every row and keep no test set."""
    frame = modelling_rows(project)
    if goal_of(project) in UNSUPERVISED:
        return frame, frame.iloc[0:0]
    test = frame.index.isin(project.values["test_rows"])
    return frame[~test], frame[test]


def folds(project, y):
    if project.values["task"] == "regression":
        return KFold(5, shuffle=True, random_state=SEED)
    smallest = int(y.value_counts().min())
    return StratifiedKFold(min(5, smallest), shuffle=True, random_state=SEED)


METRICS = {
    "average_precision": ("average_precision", "average precision (higher is better, 1.0 is perfect)"),
    "macro_f1": ("f1_macro", "macro F1 (higher is better, 1.0 is perfect)"),
    "mae": ("neg_mean_absolute_error", "mean absolute error (lower is better)"),
    "rmse": ("neg_root_mean_squared_error", "root mean squared error (lower is better)"),
}


def cv_score(project, config, model_name):
    """Cross-validated score on training rows. Returns (mean, spread) in the metric's own units."""
    train, _ = split_rows(project)
    y = target_values(project, train)
    metric = project.values["metric"]
    scores = cross_val_score(
        build(project.values["task"], config, model_name),
        train, y, cv=folds(project, y), scoring=METRICS[metric][0],
    )
    if metric in ("mae", "rmse"):
        scores = -scores
    return float(scores.mean()), float(scores.std())


def better(project, new, old):
    return new < old if project.values["metric"] in ("mae", "rmse") else new > old


class Problem:
    key = "problem"

    def step(self, project):
        frame = project.data
        columns = list(frame.columns)
        likely = ("target", "label", "churn", "class", "outcome", "price", "sales", "y")
        named = next((c for c in columns if c.lower() in likely), None)
        dates = date_columns(frame)
        numbers = [c for c in columns if is_number(frame[c])]
        if named:
            goal, guess = "predict", named
        elif dates and numbers:
            goal, guess = "forecast", numbers[0]
        else:
            goal, guess = "predict", columns[-1]
        why_goal = {
            "predict": f"'{named}' looks like an outcome, so predicting it is the usual goal." if named
                       else "Most projects predict a column. Choose another goal if you have no answer to learn from.",
            "forecast": f"Your file has a date column ('{dates[0]}') and no obvious outcome, so forecasting looks likely."
                        if dates else "",
        }[goal]
        return Step(
            self.key, "Understand the problem",
            "Agree what you want from the data before touching any model.",
            ([f"Your problem: {project.state['problem']}"] if project.state.get("problem") else []) +
            [f"Your file '{project.state['source']}' has {len(frame)} rows and {len(columns)} columns.",
             "Columns: " + ", ".join(columns)],
            [
                Decision("goal", "What do you want to do with this data?",
                         "The goal decides everything that follows: which stages you see, which models are tried and how "
                         "results are judged. " + why_goal,
                         options(*GOALS.items()), goal),
                Decision("target", "Which column is the answer? (the column to predict or forecast)",
                         f"'{guess}' looks like the outcome (by its name or position). Only you know the real goal, so check it. "
                         "If you chose to find groups, spot unusual rows or simplify the data, you do not need an answer: "
                         "choose 'None', or choose a column you already trust. It is then never used for learning, only to "
                         "check the results against.",
                         [*column_options(columns), Option(NONE, "None: there is no answer column")], guess),
            ],
            "Different questions need different methods. Predicting needs a known answer to learn from. Finding groups, "
            "spotting unusual rows and simplifying data need no answer at all. A good data scientist can finish this "
            "sentence first: 'We do X with this data, so that someone can do Y.'",
        )

    def apply(self, project, choices):
        # A step saved before goals existed has no goal decision: that was always "predict".
        goal, target = choices.get("goal", "predict"), choices["target"]
        needs_answer = goal in ("predict", "forecast")
        if target == NONE and needs_answer:
            raise ValueError("This goal needs an answer column. Choose the column to predict or forecast.")
        reference = None
        if target != NONE:
            column = project.data[target].dropna()
            unique = column.nunique()
            if unique < 2:
                raise ValueError(f"'{target}' has only one value, so there is nothing to learn from it.")
            if goal == "predict" and not is_number(column) and unique > 20:
                raise ValueError(f"'{target}' is text with {unique} different values. Choose a category or a number.")
            if goal == "forecast" and not is_number(column):
                raise ValueError(f"A forecast needs a number to forecast, and '{target}' is text.")
            if goal == "forecast" and not date_columns(project.data.drop(columns=[target])):
                raise ValueError("A forecast needs a date column, and none was found. Dates such as 2024-03-15 or "
                                 "15 Mar 2024 work.")
            if goal == "anomaly" and unique != 2:
                raise ValueError(f"To check unusual rows against '{target}', it needs exactly two values (such as "
                                 "normal and unusual). Choose 'None' or a yes/no column.")
            if goal in ("cluster", "reduce") and unique > 20:
                raise ValueError(f"'{target}' has {unique} different values, too many to compare with. Choose 'None' "
                                 "or a column with fewer categories.")
            if not needs_answer:
                reference, target = target, None
        else:
            target = None
        project.values.clear()
        project.values.update(goal=goal, target=target, reference=reference)
        if goal == "forecast":
            done = [f"Goal: forecast '{target}' over time."]
        elif goal == "predict":
            done = [f"Goal: predict '{target}'.", f"Target set to '{target}', with {project.data[target].nunique()} different values."]
        else:
            done = [f"Goal: {GOALS[goal].lower()}."]
            done.append(f"'{reference}' is kept apart and used only to check the results." if reference
                        else "No answer column. The results will be judged by how well they hold together.")
        subject = {
            "predict": f"Predicting '{target}' from {len(project.data.columns) - 1} other columns across {len(project.data)} records.",
            "forecast": f"Forecasting '{target}' over time from {len(project.data)} records.",
            "cluster": f"Finding natural groups among {len(project.data)} records described by {len(project.data.columns)} columns.",
            "anomaly": f"Spotting unusual records among {len(project.data)}, described by {len(project.data.columns)} columns.",
            "reduce": f"Simplifying {len(project.data.columns)} columns across {len(project.data)} records into a few new ones.",
        }[goal]
        return Outcome(
            done,
            [Quiz("What should you settle before choosing any algorithm?",
                  ["Which library is fastest", "What is predicted and what decision it supports",
                   "How many trees to use"], 1,
                  "The problem and its purpose decide the data, the metric and what 'good enough' means.")],
            [("What problem did you solve?",
              (f"{project.state['problem']} " if project.state.get("problem") else "") + subject)],
        )


class Task:
    key = "task"

    def step(self, project):
        target = project.values["target"]
        column = project.data[target].dropna()
        unique = column.nunique()
        findings = [f"'{target}' is {'numeric' if is_number(column) else 'text'} with {unique} different values."]
        if unique == 2:
            task = "binary"
        elif is_number(column) and unique > 10:
            task = "regression"
        else:
            task = "multiclass"
        kinds = [("regression", "Regression: predict a number")] if is_number(column) and unique > 2 else []
        if unique == 2:
            kinds.append(("binary", "Binary classification: predict one of two outcomes"))
        elif unique <= 20:
            kinds.append(("multiclass", "Multi-class classification: predict one of several categories"))
        decisions = [Decision("task", "What kind of problem is this?",
                              "This follows from the type of the target and how many values it takes.",
                              options(*kinds), task)]
        if task == "binary":
            counts = column.astype(str).value_counts()
            findings.append("Counts: " + ", ".join(f"{k} = {v}" for k, v in counts.items()))
            values = list(counts.index)
            yes = next((v for v in values if v.lower() in ("yes", "true", "1", "1.0")), counts.index[-1])
            decisions.append(Decision(
                "positive", "Which value is the one you want to catch (the 'positive' class)?",
                "Usually the rarer or more important event, such as a customer leaving.",
                column_options(values), yes))
            decisions.append(Decision(
                "cost", "Which mistake hurts more?",
                "For churn or fraud, missing a real case usually costs more than a false alarm. This is a business judgement.",
                options(("miss", "Missing a real positive case"), ("false_alarm", "Raising a false alarm"),
                        ("equal", "About the same")), "miss"))
        elif task == "regression":
            findings.append(f"Range {column.min():g} to {column.max():g}, average {column.mean():.4g}.")
            decisions.append(Decision(
                "error", "How should errors be counted?",
                "MAE treats every unit of error alike. RMSE punishes large errors much more.",
                options(("mae", "All errors equally (MAE)"), ("rmse", "Big errors are much worse (RMSE)")), "mae"))
        return Step(
            self.key, "Frame the task and define success",
            "Choose the problem type and how a result will be judged.",
            findings, decisions,
            "Accuracy can mislead: if 95% of customers stay, saying 'everyone stays' is 95% accurate and useless. "
            "Precision = of those flagged, how many were right. Recall = of the real cases, how many were found.",
        )

    def apply(self, project, choices):
        task = choices["task"]
        project.values["task"] = task
        if task == "binary":
            project.values.update(positive=choices["positive"], cost=choices["cost"], metric="average_precision")
        elif task == "multiclass":
            project.values["metric"] = "macro_f1"
        else:
            project.values["metric"] = choices.get("error", "mae")
        metric = METRICS[project.values["metric"]][1]
        why = {
            "binary": "It judges how well real cases are ranked above others, without fixing a cut-off yet.",
            "multiclass": "It gives every category equal weight, so rare ones are not ignored.",
            "regression": "It is in the same units as the target, so it is easy to explain.",
        }[task]
        quiz = {
            "binary": Quiz("95% of customers stay. A model that always says 'stays' scores what accuracy, and finds how many leavers?",
                           ["95% accuracy, no leavers", "5% accuracy, all leavers", "50% accuracy, half the leavers"], 0,
                           "This is why accuracy alone is a poor measure when one outcome is rare."),
            "multiclass": Quiz("Why use macro F1 instead of accuracy?",
                               ["It trains faster", "Every class counts equally, even rare ones", "It is always higher"], 1,
                               "Accuracy is dominated by the most common class."),
            "regression": Quiz("Which metric punishes one very large error most?",
                               ["MAE", "RMSE", "Both the same"], 1,
                               "RMSE squares errors before averaging, so large ones dominate."),
        }[task]
        return Outcome(
            [f"Task: {task}. Models will be compared using {metric}.", why],
            [quiz],
            [("Which metric did you use and why?", f"{metric}. {why}")],
        )


class Data:
    key = "data"

    def step(self, project):
        target = project.values.get("target")
        frame = project.data
        findings = []
        apart = [c for c in (target, project.values.get("reference")) if c]
        no_target = int(frame[target].isna().sum()) if target else 0
        if no_target:
            findings.append(f"{no_target} rows have no '{target}' and cannot be used for learning.")
        duplicates = int(frame.duplicated().sum())
        findings.append(f"{duplicates} rows are exact duplicates.")
        inconsistent, coded = [], []
        for column in frame.columns.drop(apart):
            variants = spelling_variants(frame[column])
            if variants:
                inconsistent.append(column)
                findings.append(
                    f"PROBLEM: '{column}' writes the same category in different ways: "
                    f"{frame[column].nunique()} spellings for {len(variants)} categories.")
            codes = placeholder_codes(frame[column])
            if codes:
                coded.append(column)
                shown = ", ".join(map(str, codes))
                findings.append(
                    f"PROBLEM: '{column}' contains {shown} in {int(frame[column].isin(codes).sum())} rows, far from "
                    "all other values. This is usually a code for 'unknown', not a real measurement.")
        missing = frame.drop(columns=apart).isna().mean()
        for column, share in missing[missing > 0].items():
            findings.append(f"'{column}' is missing in {share:.1%} of rows.")
        for column in frame.columns.drop(apart):
            series = frame[column]
            if is_number(series):
                findings.append(f"'{column}': number, {series.min():g} to {series.max():g}, middle value {series.median():g}")
            else:
                top = series.value_counts().head(3).index.astype(str)
                findings.append(f"'{column}': text, {series.nunique()} different values, e.g. {', '.join(top)}")
        decisions = [Decision(
            "duplicates", "What should happen to exact duplicate rows?",
            "A duplicate that lands in both training and test lets the model 'remember' the answer. "
            "Keep them only if repeats are real, separate events.",
            options(("drop", "Remove them"), ("keep", "Keep them")), "drop" if duplicates else "keep")]
        if inconsistent:
            decisions.append(Decision(
                "merge_spellings", "In which columns should different spellings be merged?",
                "'Yearly' and 'yearly' mean the same thing. Left apart, the model treats them as different groups, "
                "and the rare spelling has too few rows to learn from.",
                column_options(inconsistent), inconsistent, multiple=True))
        if coded:
            decisions.append(Decision(
                "placeholders", "In which columns should these codes be treated as missing?",
                "A code read as a real number distorts averages and scaling. As missing, it is filled in like "
                "other gaps. Check with whoever owns the data.",
                column_options(coded), coded, multiple=True))
        return Step(
            self.key, "Understand the data",
            "Check quality before trusting anything the data says.",
            findings, decisions,
            "Look at every column and ask: what does it mean, would I know it at the moment of prediction, "
            "and do its values make sense? Many failed projects failed here, not in the model.",
        )

    def apply(self, project, choices):
        project.values["drop_duplicates"] = choices["duplicates"] == "drop"
        merged = choices.get("merge_spellings", [])
        coded = choices.get("placeholders", [])
        project.values["spellings"] = {c: spelling_variants(project.data[c]) for c in merged}
        project.values["placeholders"] = {c: placeholder_codes(project.data[c]) for c in coded}
        rows = modelling_rows(project)
        done = [f"{len(rows)} rows will be used."]
        if merged:
            done.append(f"Different spellings were merged in: {', '.join(merged)}.")
        if coded:
            done.append(f"Placeholder codes are now treated as missing in: {', '.join(coded)}.")
        return Outcome(
            done,
            [Quiz("A column is filled in only AFTER a customer cancels. Should the model use it?",
                  ["Yes, it is very predictive", "No, it will not exist at prediction time", "Only in the test set"], 1,
                  "This is data leakage: great scores in development, useless in real life.")],
            [("What data quality checks did you do?",
              "Missing values, duplicate rows, value ranges, category counts, inconsistent spellings and "
              f"placeholder codes. {' '.join(done)}")],
        )


class Split:
    key = "split"

    def step(self, project):
        frame = modelling_rows(project)
        column = split_column(frame, project.values["target"])
        findings = [f"There are {len(frame)} usable rows."]
        decisions = []
        ordered = date_columns(frame.drop(columns=[c for c in (project.values["target"], column) if c]))
        size_why = "20% is a common balance: enough to measure reliably, while keeping most rows for learning."
        if column:
            held = int((frame[column].astype(str).str.strip().str.lower() == "test").sum())
            findings.append(
                f"Your file already has a '{column}' column marking {held} rows ({held / len(frame):.0%}) as test.")
            decisions.append(Decision(
                "method", "How should the test rows be chosen?",
                "Someone prepared this split, so using it makes your score comparable with theirs. Either way, "
                f"'{column}' is never used as an input.",
                options(("file", f"Use the '{column}' column in the file"), ("random", "Make a new random split")),
                "file"))
            size_why = "Only used if you choose a new random split. " + size_why
        elif ordered:
            findings.append(f"Your rows have a time order (date column: {', '.join(ordered)}). Real predictions are made "
                            "about the future, so testing on the most recent rows is the honest check.")
            findings.append("Cross-validation inside the training rows stays shuffled, so its scores are a little optimistic "
                            "compared with the final test.")
            decisions.append(Decision(
                "method", "How should the test rows be chosen?",
                "A random split lets the model peek at the future: it may train on rows from after some test rows. "
                "Holding back the most recent rows mimics real use.",
                options(("time", "Hold back the most recent rows"), ("random", "Make a random split")), "time"))
            if len(ordered) > 1:
                decisions.append(Decision(
                    "order_by", "Which date column decides what is 'recent'?",
                    "Rows are sorted by this column and the latest ones are locked away.",
                    column_options(ordered), ordered[0]))
        else:
            findings.append("The split is random. If your rows have a time order, a time-based split is better.")
        decisions.append(Decision("test_size", "How much data should be held back for the final test?", size_why,
                                  options(("0.15", "15%"), ("0.2", "20%"), ("0.3", "30%")), "0.2"))
        return Step(
            self.key, "Set aside a test set",
            "Lock some data away now, before learning anything from it.",
            findings, decisions,
            "The test set is an exam the model has never seen. While building we use cross-validation instead: "
            "split the training data into 5 parts, learn on 4, score on the 5th, and repeat.",
        )

    def apply(self, project, choices):
        frame = modelling_rows(project)
        column = split_column(frame, project.values["target"])
        project.values["split_column"] = column
        labels = None
        if project.values["task"] != "regression":
            labels = target_values(project, frame)
            if labels.value_counts().min() < 5:
                raise ValueError("Each category needs at least 5 rows. Combine or remove very rare categories.")
        notes = []
        method = choices.get("method")

        def check_classes(kept, advice):
            if labels is not None and (labels[kept].nunique() < labels.nunique() or labels[kept].value_counts().min() < 5):
                raise ValueError(f"The training rows would have too few of some category. {advice}")

        if method == "file":
            marked = frame[column].astype(str).str.strip().str.lower() == "test"
            train, test = frame.index[~marked], frame.index[marked]
            check_classes(~marked, "Choose a random split.")
            how = f"Used the file's own '{column}' column"
            del choices["test_size"]  # not used, so not recorded
        elif method == "time":
            ordered = date_columns(frame.drop(columns=[c for c in (project.values["target"], column) if c]))
            by = choices.get("order_by") or ordered[0]
            when = parse_dates(frame[by])
            if when.isna().mean() > 0.1:
                raise ValueError(f"More than 10% of the dates in '{by}' could not be read. Choose a random split.")
            size = float(choices["test_size"])
            order = frame.index[np.argsort(when.to_numpy(), kind="stable")]
            cut = len(order) - max(1, round(len(order) * size))
            train, test = order[:cut], order[cut:]
            check_classes(frame.index.isin(train), "Choose a random split.")
            notes.append(f"Rows are ordered by '{by}'. The test rows are the most recent ones, so the model is tested on "
                         "the future of what it learned from.")
            how = f"Held back the most recent {size:.0%} of rows by '{by}'"
        else:
            size = float(choices["test_size"])
            train, test = train_test_split(frame.index, test_size=size, random_state=SEED, stratify=labels)
            if labels is not None:
                notes.append("The split is stratified: both parts have the same mix of outcomes.")
            how = f"Held out a random {size:.0%}"
        project.values["test_rows"] = [int(i) for i in test]
        quizzes = [Quiz("Why split BEFORE filling missing values or scaling?",
                        ["So test rows cannot influence what the model learns", "It runs faster", "Scaling needs fewer rows"], 0,
                        "Even an average computed with test rows leaks information into training.")]
        if method == "time":
            quizzes.append(Quiz("Why test on the most recent rows instead of a random sample?",
                                ["It is quicker to compute", "A random split lets the model learn from the future",
                                 "Recent rows are always cleaner"], 1,
                                "In real use you only know the past. A random split mixes future rows into training."))
        return Outcome(
            [f"{len(train)} rows for training, {len(test)} locked away for the final test.", *notes],
            quizzes,
            [("How did you validate the model?",
              f"{how} as an untouched test set and used cross-validation on the rest.")],
        )


class Prepare:
    key = "prepare"

    def step(self, project):
        train, _ = split_rows(project)
        supervised = goal_of(project) == "predict"
        y = target_values(project, train) if supervised else None
        columns = input_columns(project, train)
        dates = date_columns(train[columns])
        texts = [c for c in text_columns(train[columns]) if c not in dates]
        drops, findings, reasons = [], [], []
        for column in columns:
            series = train[column]
            unique = series.nunique()
            reason = None
            if unique <= 1:
                reason = "has a single value, so it carries no information"
            elif column in dates or column in texts:
                continue
            elif not is_number(series) and unique > max(50, 0.5 * len(train)):
                reason = "is nearly unique per row (an ID or free text)"
            elif (is_number(series) and unique == len(train) and (series.dropna() % 1 == 0).all()
                  and any(word in column.lower() for word in ("id", "index", "unnamed"))):
                reason = "is a row identifier"
            elif supervised and project.values["task"] == "binary" and is_number(series) and unique > 2:
                filled = series.fillna(series.median())
                strength = roc_auc_score(y, filled)
                if max(strength, 1 - strength) > 0.98:
                    reason = "predicts the target almost perfectly, which often means leakage"
            if reason:
                drops.append(column)
                reasons.append(f"'{column}' {reason}")
        findings += reasons or ["No identifier, constant or suspicious columns were found."]
        if dates:
            findings.append(f"Date columns: {', '.join(dates)}. A date as text is useless to a model, but its year, month "
                            "and weekday are not.")
        if texts:
            findings.append(f"Free-text columns: {', '.join(texts)}. Their words can be counted and weighted (TF-IDF) "
                            "so the model can learn from what was written.")
        if supervised and project.values["task"] == "binary":
            findings.append(f"In the training data, {y.mean():.1%} of rows are '{project.values['positive']}'.")
        gaps = int(train[columns].isna().sum().sum())
        findings.append(f"{gaps} missing input values in the {'training ' if supervised else ''}data.")
        decisions = [
            Decision("drop", "Which columns should be left out?",
                     "; ".join(reasons) or "Nothing stands out. Drop any column you would not know at prediction time.",
                     column_options(columns), drops, multiple=True),
        ]
        if dates:
            decisions.append(Decision(
                "dates", "Which date columns should become year, month and weekday features?",
                "A date column left unused is dropped. Turned into parts, it lets the model see seasons and trends.",
                column_options(dates), dates, multiple=True))
        if texts:
            decisions.append(Decision(
                "texts", "Which text columns should be turned into word features?",
                "Each of the most useful words becomes a column, weighted by how special it is to that row. "
                "A text column left unused is dropped.",
                column_options(texts), texts, multiple=True))
        decisions += [
            Decision("numeric_impute", "How should missing numbers be filled?",
                     "The median is not pulled around by extreme values.",
                     options(("median", "Median (middle value)"), ("mean", "Mean (average)")), "median"),
            Decision("categorical_impute", "How should missing text values be filled?",
                     "Labelling them keeps the fact that they were missing, which can itself be informative.",
                     options(("label_missing", "Mark as '(missing)'"), ("most_frequent", "Use the most common value")),
                     "label_missing"),
        ]
        return Step(
            self.key, "Prepare the data",
            "Remove what should not be used and handle gaps.",
            findings, decisions,
            "Models need numbers with no gaps. Text categories become one column per value (one-hot encoding). "
            "Numbers are scaled to similar ranges so no column wins just by having bigger units. All of this is learned "
            f"from {'training rows only' if supervised else 'your rows'}, inside the pipeline.",
        )

    def apply(self, project, choices):
        train, _ = split_rows(project)
        supervised = goal_of(project) == "predict"
        columns = input_columns(project, train)
        found_dates = date_columns(train[columns])
        found_texts = [c for c in text_columns(train[columns]) if c not in found_dates]
        dropped = set(choices["drop"])
        dates = [c for c in choices.get("dates", []) if c in found_dates and c not in dropped]
        texts = [c for c in choices.get("texts", []) if c in found_texts and c not in dropped]
        # A date or text column that was not turned into features cannot be used as it is.
        unused = (set(found_dates) | set(found_texts)) - set(dates) - set(texts)
        keep = [c for c in columns if c not in dropped and c not in unused]
        if not keep:
            raise ValueError("At least one input column is needed.")
        numeric = [c for c in keep if is_number(train[c])]
        categorical = [c for c in keep if c not in numeric and c not in dates and c not in texts]
        project.values["config"] = {
            "numeric": numeric,
            "categorical": categorical,
            "dates": dates,
            "texts": texts,
            "ratios": [],
            "numeric_impute": choices["numeric_impute"],
            "categorical_impute": choices["categorical_impute"],
            "scale": True,
            # Stored with the model, so new data is cleaned the same way.
            "spellings": project.values.get("spellings", {}),
            "placeholders": project.values.get("placeholders", {}),
        }
        left_out = ", ".join([*choices["drop"], *sorted(unused)]) or "none"
        done = [f"Left out: {left_out}.",
                f"{len(numeric)} number columns will be filled and scaled.",
                f"{len(categorical)} text columns will be filled and one-hot encoded."]
        if dates:
            done.append(f"{len(dates)} date column(s) become year, month and weekday: {', '.join(dates)}.")
        if texts:
            done.append(f"{len(texts)} text column(s) become word features: {', '.join(texts)}.")
        quizzes = [Quiz("Why drop a customer ID column?",
                        ["IDs are too large", "The model could memorise individuals instead of learning patterns",
                         "One-hot encoding cannot read it"], 1,
                        "An ID says nothing about a new customer, so anything learned from it will not carry over.")]
        if not supervised:
            quizzes.append(Quiz("Income is in rupees (tens of thousands) and age is in years. Grouping rows by distance without "
                                "scaling, which column decides the groups?",
                                ["Age, because it is more important", "Income, because its numbers are far bigger",
                                 "Neither, distance ignores units"], 1,
                                "Distance adds up raw differences, so the column with the biggest numbers dominates. "
                                "Scaling puts every column on the same footing."))
        return Outcome(
            done,
            quizzes,
            [("How did you prepare the data?",
              f"Left out {left_out}; filled numbers with the {choices['numeric_impute']}; scaled them; one-hot encoded "
              "text categories" + ("; turned dates into year, month and weekday" if dates else "")
              + ("; turned free text into word features" if texts else "")
              + (". All steps are fitted on training data inside a pipeline, which prevents leakage."
                 if supervised else ". All steps are fitted inside one pipeline, so new rows are treated the same way."))],
        )


class Features:
    key = "features"

    def candidates(self, project):
        train, _ = split_rows(project)
        numeric = [c for c in project.values["config"]["numeric"]
                   if train[c].nunique() > 2 and train[c].min() >= 0]
        return [(a, b) for a in numeric for b in numeric if a != b][:30]

    def step(self, project):
        config = {**project.values["config"], "ratios": []}
        base, spread = cv_score(project, config, "linear")
        trials = []
        for pair in self.candidates(project):
            mean, _ = cv_score(project, {**config, "ratios": [list(pair)]}, "linear")
            if better(project, mean, base):
                trials.append((abs(mean - base), pair, mean))
        trials.sort(reverse=True)
        useful = trials[:4]
        # Only recommend gains clearly larger than the usual fold-to-fold noise.
        recommended = [str(i) for i, (gain, _, _) in enumerate(useful) if gain > spread / 2][:2]
        findings = [f"Score with the original columns: {base:.4g} (varies by about {spread:.2g} between folds)."]
        findings += [f"Adding '{a} per {b}' gives {mean:.4g}" for _, (a, b), mean in useful]
        if not useful:
            findings.append("No simple ratio of two number columns improved the score.")
        project.values["offered_ratios"] = [list(pair) for _, pair, _ in useful]
        return Step(
            self.key, "Engineer features",
            "Try new inputs built from existing ones, and keep only what helps.",
            findings,
            [Decision("ratios", "Which new features should be added?",
                      "Only gains clearly bigger than the noise are recommended. Tiny gains are usually luck.",
                      [Option(str(i), f"{a} per {b}") for i, (_, (a, b), _) in enumerate(useful)],
                      recommended, multiple=True)],
            "A feature is an input to the model. Good features come mostly from understanding the business: "
            "'support calls per month' says more than total calls. Always measure whether a new feature helps.",
        )

    def apply(self, project, choices):
        offered = project.values.pop("offered_ratios", [])
        chosen = [offered[int(i)] for i in choices["ratios"]]
        project.values["config"]["ratios"] = chosen
        names = ", ".join(f"{a} per {b}" for a, b in chosen) or "none"
        return Outcome(
            [f"New features added: {names}."],
            [Quiz("A new feature raises the score by 0.001 while scores vary by 0.03 between folds. What is it?",
                  ["A clear improvement", "Most likely noise", "Proof of leakage"], 1,
                  "A change much smaller than the natural variation cannot be told apart from chance.")],
            [("Did you engineer any features?",
              f"Tested ratios between number columns with cross-validation. Added: {names}.")],
        )


class Model:
    key = "model"

    def step(self, project):
        config = project.values["config"]
        results = {name: cv_score(project, config, name) for name in model_choices(project.values["task"])}
        lower = project.values["metric"] in ("mae", "rmse")
        ranked = sorted(results, key=lambda n: results[n][0], reverse=not lower)
        best = ranked[0]
        # Prefer the simple model when it is within the noise of the winner.
        recommended = best
        if "linear" != best and abs(results["linear"][0] - results[best][0]) <= results[best][1]:
            recommended = "linear"
        if best == "baseline":
            recommended = "linear"
        project.values["scores"] = results
        findings = [f"{NAMES[n]}: {results[n][0]:.4g} (± {results[n][1]:.2g})" for n in ranked]
        if best == "baseline" or not better(project, results[recommended][0], results["baseline"][0]):
            findings.append("WARNING: no model beats the baseline. The inputs may not predict this target.")
        why = (f"{NAMES['linear']} is within the noise of the best score and is much easier to explain."
               if recommended == "linear" and best != "linear" else f"{NAMES[recommended]} has the best cross-validated score.")
        return Step(
            self.key, "Train and compare models",
            f"Compare on {METRICS[project.values['metric']][1]}, using training data only.",
            findings,
            [Decision("model", "Which model do you want to keep?", why,
                      options(*[(n, NAMES[n]) for n in ranked if n != "baseline"]), recommended)],
            "Start with a baseline that ignores the inputs: it is the score to beat. A linear model adds up weighted "
            "inputs. A random forest averages many decision trees. Gradient boosting builds trees one after another, "
            "each fixing the last one's mistakes.",
        )

    def apply(self, project, choices):
        name = choices["model"]
        project.values["model"] = name
        scores = project.values["scores"]
        mean, base = scores[name][0], scores["baseline"][0]
        return Outcome(
            [f"Chosen: {NAMES[name]}. Cross-validated {mean:.4g} against a baseline of {base:.4g}."],
            [Quiz("Why compare against a baseline?",
                  ["To show the model learned something beyond guessing", "It makes training faster",
                   "Libraries require it"], 0,
                  "A score means little until you know what doing nothing clever would score.")],
            [("Which models did you try and why did you pick this one?",
              "; ".join(f"{NAMES[n]} {s[0]:.4g}" for n, s in scores.items()) + f". Chose {NAMES[name]}."),
             (f"How does your {NAMES[name].lower()} work?", {
                 "linear": "It gives each input a weight and adds them up; for classification the sum becomes a probability.",
                 "random_forest": "Many trees are each trained on a random sample of rows and columns, then averaged, which reduces overfitting.",
                 "gradient_boosting": "Small trees are added one at a time, each correcting the errors left so far.",
             }[name])],
        )


class Evaluate:
    key = "evaluate"

    def threshold_table(self, project):
        """Compare cut-offs using out-of-fold predictions, so the test set stays untouched."""
        train, _ = split_rows(project)
        y = target_values(project, train)
        pipeline = build("binary", project.values["config"], project.values["model"])
        probability = cross_val_predict(pipeline, train, y, cv=folds(project, y), method="predict_proba")[:, 1]
        beta = {"miss": 2.0, "false_alarm": 0.5, "equal": 1.0}[project.values["cost"]]
        grid = [round(t, 2) for t in np.arange(0.05, 0.96, 0.05)]
        # A cut-off that flags nearly everyone is useless, so require precision clearly above chance.
        needed = y.mean() + 0.3 * (1 - y.mean())
        useful = [t for t in grid if precision_score(y, probability >= t, zero_division=0) >= needed] or grid
        best = max(useful, key=lambda t: fbeta_score(y, probability >= t, beta=beta, zero_division=0))
        positive = np.asarray(y) == 1
        curve = []
        for t in grid:
            flagged = probability >= t
            curve.append({"t": t, "tp": int((flagged & positive).sum()), "fp": int((flagged & ~positive).sum()),
                          "fn": int((~flagged & positive).sum()), "tn": int((~flagged & ~positive).sum())})
        rows = []
        for t in sorted({best, 0.2, 0.35, 0.5, 0.7}):
            predicted = probability >= t
            rows.append((t, precision_score(y, predicted, zero_division=0), recall_score(y, predicted, zero_division=0),
                         int(predicted.sum()), len(y)))
        return best, rows, curve

    def step(self, project):
        decisions, findings = [], []
        if project.values["task"] == "binary":
            best, rows, project.values["curve"] = self.threshold_table(project)
            for t, precision, recall, flagged, total in rows:
                findings.append(f"Cut-off {t:.2f}: flags {flagged} of {total}; precision {precision:.0%}, recall {recall:.0%}")
            decisions.append(Decision(
                "threshold", "Above what probability should a case be flagged?",
                "It best matches which mistake you said hurts more, among cut-offs whose flags are clearly better than "
                "picking customers or cases at random.",
                [Option(f"{r[0]:.2f}", f"{r[0]:.2f}") for r in rows], f"{best:.2f}"))
        else:
            findings.append("The final model will now be trained on all training rows and scored once on the test set.")
        if project.state["test_looks"]:
            findings.append(f"WARNING: the test set has already been used {project.state['test_looks']} time(s). "
                            "Changing the model after seeing it makes the test score optimistic.")
        return Step(
            self.key, "Evaluate on the test set",
            "Take the final exam, once, and study the mistakes.",
            findings, decisions,
            "A confusion matrix counts the four outcomes: correct alarms, false alarms, missed cases and correct "
            "passes. Lowering the cut-off catches more real cases but raises more false alarms.",
        )

    def apply(self, project, choices):
        values = project.values
        task = values["task"]
        train, test = split_rows(project)
        y_train, y_test = target_values(project, train), target_values(project, test)
        pipeline = build(task, values["config"], values["model"]).fit(train, y_train)
        done, interview = [], []

        if task == "binary":
            threshold = float(choices["threshold"])
            probability = pipeline.predict_proba(test)[:, 1]
            predicted = (probability >= threshold).astype(int)
            tn, fp, fn, tp = confusion_matrix(y_test, predicted, labels=[0, 1]).ravel()
            metrics = {
                "average_precision": average_precision_score(y_test, probability),
                "precision": precision_score(y_test, predicted, zero_division=0),
                "recall": recall_score(y_test, predicted, zero_division=0),
                "f1": f1_score(y_test, predicted, zero_division=0),
                "roc_auc": roc_auc_score(y_test, probability),
            }
            values["threshold"] = threshold
            done.append(f"Of {tp + fn} real cases ({values['target']} = {values['positive']}), "
                        f"the model caught {tp} and missed {fn}.")
            done.append(f"It raised {fp} false alarms and correctly passed {tn}.")
            quiz = Quiz(f"The model flagged {tp + fp} cases and {tp} were right. What is {tp}/{tp + fp}?",
                        ["Recall", "Precision", "Accuracy"], 1,
                        "Precision is the share of flagged cases that were real. Recall divides by all real cases.")
        else:
            predicted = pipeline.predict(test)
            if task == "multiclass":
                metrics = {"macro_f1": f1_score(y_test, predicted, average="macro"),
                           "accuracy": float((predicted == y_test).mean())}
                wrong = pd.Series(list(zip(y_test, predicted)))[np.asarray(predicted != y_test)].value_counts().head(3)
                done += [f"Common mistake: true '{a}' predicted as '{b}' ({n} times)" for (a, b), n in wrong.items()]
            else:
                metrics = {"mae": mean_absolute_error(y_test, predicted),
                           "rmse": float(np.sqrt(mean_squared_error(y_test, predicted))),
                           "r2": r2_score(y_test, predicted)}
                done.append(f"A typical prediction is off by about {metrics['mae']:.4g} (target average {y_test.mean():.4g}).")
            quiz = Quiz("Cross-validation was much better than the test score. What is the most likely reason?",
                        ["Overfitting to choices made on the training data, or an unlucky small test set",
                         "The test set is too easy", "The metric is broken"], 0,
                        "Check the test set size, any leakage, and how many options were tried.")

        metrics = {k: float(v) for k, v in metrics.items()}
        main = values["metric"]
        cv = values["scores"][values["model"]][0]
        done.insert(0, "Test results: " + ", ".join(f"{k} {v:.3f}" for k, v in metrics.items()))
        done.append(f"{main}: {cv:.3f} in cross-validation, {metrics[main]:.3f} on the test set.")

        importance = permutation_importance(
            pipeline, test, y_test, n_repeats=10, random_state=SEED, scoring=METRICS[main][0])
        used = set(values["config"]["numeric"] + values["config"]["categorical"] + values["config"]["dates"] + values["config"]["texts"])
        ranked = sorted(((float(m), c) for c, m in zip(test.columns, importance.importances_mean) if c in used),
                        reverse=True)
        top = [c for m, c in ranked if m > 0][:5]
        values.update(metrics=metrics, importance=[[c, m] for m, c in ranked])
        project.state["test_looks"] += 1
        report.save_model(project, pipeline)
        done.append("Inputs the model relies on most: " + (", ".join(top) or "none clearly"))
        interview.append(("How well did the model perform?", " ".join(done[:3])))
        interview.append(("Which features mattered most and how do you know?",
                          f"{', '.join(top) or 'None stood out'}. Measured by permutation importance: shuffle one column "
                          "and see how much the score drops. It shows what the model uses, not what causes the outcome."))
        return Outcome(done, [quiz], interview)


VERDICTS = {
    "trial": "Try it on a small group first",
    "use": "Use it now",
    "improve": "Not good enough yet: collect better data",
}


class Recommend:
    key = "recommend"

    def step(self, project):
        top = [c for c, m in project.values["importance"] if m > 0][:3]
        train, _ = split_rows(project)
        findings = [f"Strongest inputs: {', '.join(top) or 'none clearly'}"]
        y = target_values(project, train)
        if project.values["task"] != "multiclass":
            for column in top:
                groups = train[column]
                if is_number(groups) and groups.nunique() > 6:
                    edges = np.unique(groups.quantile([0, 0.25, 0.5, 0.75, 1]))
                    labels = [f"{low:g} to {high:g}" for low, high in zip(edges[:-1], edges[1:])]
                    groups = pd.cut(groups, edges, labels=labels, include_lowest=True)
                rates = y.groupby(groups, observed=True).mean()
                shown = ", ".join(
                    f"{k}: {v:.0%}" if project.values["task"] == "binary" else f"{k}: {v:.4g}"
                    for k, v in rates.items())
                label = "rate" if project.values["task"] == "binary" else "average"
                findings.append(f"{label.title()} of '{project.values['target']}' by {column} -> {shown}")
        return Step(
            self.key, "Explain and recommend",
            "Turn the model into something a decision-maker can act on.",
            findings,
            [Decision("verdict", "What would you recommend?",
                      "A trial with a comparison group shows whether acting on the predictions really helps.",
                      options(*VERDICTS.items()), "trial")],
            "A pattern is not a cause. If month-to-month customers leave more, moving them to a yearly contract "
            "might help, but only an experiment can show that.",
        )

    def apply(self, project, choices):
        project.values["verdict"] = choices["verdict"]
        top = [c for c, m in project.values["importance"] if m > 0][:3]
        outcome = Outcome(
            ["Written: report.docx, interview_notes.docx and a script that retrains your model.",
             f"Your recommendation: {VERDICTS[choices['verdict']]}."],
            [Quiz("The model shows customers with many support calls leave more often. What can you safely claim?",
                  ["Support calls cause leaving", "The two go together; test before claiming cause",
                   "Stopping calls would reduce churn"], 1,
                  "Both may come from something else, such as a faulty service.")],
            [("What did you recommend and what are the limits?",
              f"Recommendation: {choices['verdict']}. Main drivers: {', '.join(top) or 'unclear'}. Limits: one dataset, "
              "a random rather than time-based split, light model tuning, and correlation is not causation.")],
        )
        report.export(project, outcome)
        return outcome


STAGES = [Problem(), Task(), Data(), Split(), Prepare(), Features(), Model(), Evaluate(), Recommend()]
