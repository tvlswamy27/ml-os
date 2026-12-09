"""Files a finished project leaves behind: model, retraining script, report and interview notes."""

import json
import re
from dataclasses import asdict
from pathlib import Path

import joblib
import pandas as pd
from docx import Document

from mlos.guided import timeseries

# A fixed script: it reads decisions from config.json, so no data is ever turned into code.
TRAIN_SCRIPT = '''"""Retrain the model from the recorded decisions. Run: python train.py"""

import json
from pathlib import Path

import joblib
import pandas as pd
from pipeline_steps import build

here = Path(__file__).resolve().parent
config = json.loads((here / "config.json").read_text(encoding="utf-8"))
data = pd.read_csv(here.parent / "data.csv").dropna(subset=[config["target"]])
if config["drop_duplicates"]:
    data = data.drop_duplicates()
train = data[~data.index.isin(config["test_rows"])]

y = train[config["target"]]
if config["task"] == "binary":
    y = (y.astype(str) == config["positive"]).astype(int)
elif config["task"] == "multiclass":
    y = y.astype(str)

pipeline = build(config["task"], config["config"], config["model"]).fit(train, y)
joblib.dump(pipeline, here / "retrained_pipeline.joblib")
print("Saved retrained_pipeline.joblib")
'''

FIT_SCRIPT = '''"""Refit the model from the recorded decisions. Run: python train.py"""

import json
from pathlib import Path

import joblib
import pandas as pd
from pipeline_steps import build_unsupervised

here = Path(__file__).resolve().parent
config = json.loads((here / "config.json").read_text(encoding="utf-8"))
data = pd.read_csv(here.parent / "data.csv")
if config["target"]:
    data = data.dropna(subset=[config["target"]])
if config["drop_duplicates"]:
    data = data.drop_duplicates()

size = config.get("k") or config.get("share") or config.get("components")
pipeline = build_unsupervised(config["goal"], config["config"], config["model"], size).fit(data)
joblib.dump(pipeline, here / "retrained_pipeline.joblib")
print("Saved retrained_pipeline.joblib")
'''

FORECAST_SCRIPT = '''"""Refit the forecasting model from the recorded decisions. Run: python train.py"""

import json
from pathlib import Path

import joblib
import pandas as pd
from timeseries_steps import make, tidy_series

here = Path(__file__).resolve().parent
config = json.loads((here / "config.json").read_text(encoding="utf-8"))
data = pd.read_csv(here.parent / "data.csv")
series = tidy_series(data, config["date"], config["target"], config["freq"], config["aggregate"], config["fill"])
model = make(config["model"], config["freq"], config["period"], config["lags"], config["calendar"]).fit(series)
print(f"Forecast for the next {config['horizon']} steps:", model.forecast(config["horizon"]).round(3))
joblib.dump(model, here / "retrained_model.joblib")
print("Saved retrained_model.joblib")
'''

SCRIPTS = {"predict": TRAIN_SCRIPT, "forecast": FORECAST_SCRIPT, "cluster": FIT_SCRIPT, "anomaly": FIT_SCRIPT,
           "reduce": FIT_SCRIPT}

SAVED_KEYS = ("goal", "target", "reference", "task", "positive", "threshold", "drop_duplicates", "test_rows", "config",
              "model", "metric", "k", "share", "components", "date", "freq", "period", "horizon", "aggregate", "fill",
              "lags", "calendar", "test_periods")


def save_model(project, pipeline):
    folder = project.folder / "export"
    folder.mkdir(exist_ok=True)
    config = {k: project.values[k] for k in SAVED_KEYS if k in project.values}
    config.setdefault("goal", "predict")
    joblib.dump({"pipeline": pipeline, "config": config}, folder / "model.joblib")
    (folder / "config.json").write_text(json.dumps(config, indent=2), encoding="utf-8")
    here = Path(__file__).parent
    if config["goal"] == "forecast":
        (folder / "timeseries_steps.py").write_text((here / "timeseries.py").read_text(encoding="utf-8"), encoding="utf-8")
    else:
        (folder / "pipeline_steps.py").write_text((here / "pipeline.py").read_text(encoding="utf-8"), encoding="utf-8")
    (folder / "train.py").write_text(SCRIPTS[config["goal"]], encoding="utf-8")


def save_results(project, table):
    """The main output for goals that have one: groups, flagged rows, components or the forecast."""
    folder = project.folder / "export"
    folder.mkdir(exist_ok=True)
    table.to_csv(folder / "results.csv", index=False)


def forecast_from(config, frame):
    """Forecast the next `horizon` steps from a table of dates and values."""
    series = timeseries.tidy_series(frame, config["date"], config["target"], config["freq"], config["aggregate"], config["fill"])
    if len(series) < 20:
        raise ValueError(f"Only {len(series)} usable periods were found in this file. At least 20 are needed.")
    model = timeseries.make(config["model"], config["freq"], config["period"], config["lags"], config["calendar"]).fit(series)
    steps = config["horizon"]
    dates = pd.date_range(series.index[-1] + pd.tseries.frequencies.to_offset(config["freq"]), periods=steps, freq=config["freq"])
    return pd.DataFrame({config["date"]: dates, f"{config['target']}_forecast": model.forecast(steps).round(4)})


def predict(project, data_path):
    """Apply the saved model to new rows. Raw columns go in; preparation happens inside."""
    path = project.folder / "export" / "model.joblib"
    if not path.exists():
        raise ValueError("No model yet. Finish the evaluation stage first.")
    saved = joblib.load(path)  # only ever loads the file this project wrote itself
    pipeline, config = saved["pipeline"], saved["config"]
    frame = pd.read_csv(data_path)
    goal = config.get("goal", "predict")
    if goal == "forecast":
        for column in (config["date"], config["target"]):
            if column not in frame.columns:
                raise ValueError(f"The file needs the columns '{config['date']}' and '{config['target']}'.")
        return forecast_from(config, frame)
    result = frame.copy()
    if goal == "cluster":
        result["group"] = pipeline.predict(frame) + 1
    elif goal == "anomaly":
        result["anomaly_score"] = pipeline.decision_function(frame).round(4)
        result["is_anomaly"] = pipeline.predict(frame) == 1
    elif goal == "reduce":
        components = pipeline.transform(frame)
        for i in range(components.shape[1]):
            result[f"component_{i + 1}"] = components[:, i].round(4)
    elif config["task"] == "binary":
        probability = pipeline.predict_proba(frame)[:, 1]
        result["probability"] = probability.round(4)
        result["flagged"] = probability >= config["threshold"]
    else:
        result["prediction"] = pipeline.predict(frame)
    return result


def export(project, final_outcome):
    final = {"title": "Explain and recommend", "decisions": [], "outcome": asdict(final_outcome)}
    write_documents(project, [*project.state["history"].values(), final])


def text(value):
    """Word files reject control characters, which can arrive in column names or typed text."""
    return re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]", "", str(value))


def write_documents(project, entries):
    """The project report and interview notes, as Word documents."""
    folder = project.folder / "export"
    folder.mkdir(exist_ok=True)
    title = project.state.get("name") or project.state["source"]

    report = Document()
    report.core_properties.author = "PrismPath"
    report.add_heading(text(title), 0)
    if project.state.get("problem"):
        report.add_heading("The problem", 1)
        report.add_paragraph(text(project.state["problem"]))
    goal = project.values.get("goal", "predict")
    target, reference = project.values.get("target"), project.values.get("reference")
    focus = {
        "predict": f"Predicted column: {target}",
        "forecast": f"Forecast column: {target}, by date column {project.values.get('date')}",
        "cluster": "Goal: find natural groups" + (f" (checked against '{reference}')" if reference else ""),
        "anomaly": "Goal: spot unusual rows" + (f" (checked against '{reference}')" if reference else ""),
        "reduce": "Goal: simplify many columns into a few components",
    }[goal]
    report.add_paragraph(text(focus))

    notes = Document()
    notes.core_properties.author = "PrismPath"
    notes.add_heading(text(f"Interview notes: {title}"), 0)
    notes.add_paragraph("Cover the answers, say yours out loud, then compare. Use your own words in an interview.")

    for number, entry in enumerate(entries, start=1):
        report.add_heading(text(f"{number}. {entry['title']}"), 1)
        for decision in entry["decisions"]:
            chosen = decision.get("label", decision["chosen"])
            if isinstance(chosen, list):
                chosen = ", ".join(map(str, chosen)) or "none"
            changed = "" if decision["chosen"] == decision["recommended"] else " (you overrode the recommendation)"
            line = report.add_paragraph(style="List Bullet")
            line.add_run(text(decision["prompt"]) + " ").bold = True
            line.add_run(text(f"{chosen}{changed}"))
        for done in entry["outcome"]["done"]:
            report.add_paragraph(text(done), style="List Bullet")
        for question, answer in entry["outcome"]["interview"]:
            notes.add_heading(text(question), 2)
            notes.add_paragraph(text(answer))

    notes.add_heading("Concept questions from this project", 1)
    for entry in entries:
        for quiz in entry["outcome"]["quiz"]:
            notes.add_heading(text(quiz["question"]), 2)
            notes.add_paragraph(text(f"{quiz['options'][quiz['answer']]}. {quiz['explanation']}"))

    report.save(folder / "report.docx")
    notes.save(folder / "interview_notes.docx")
