"""Files a finished project leaves behind: model, retraining script, report and interview notes."""

import json
from dataclasses import asdict
from pathlib import Path

import joblib
import pandas as pd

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

SAVED_KEYS = ("target", "task", "positive", "threshold", "drop_duplicates", "test_rows", "config", "model", "metric")


def save_model(project, pipeline):
    folder = project.folder / "export"
    folder.mkdir(exist_ok=True)
    config = {k: project.values[k] for k in SAVED_KEYS if k in project.values}
    joblib.dump({"pipeline": pipeline, "config": config}, folder / "model.joblib")
    (folder / "config.json").write_text(json.dumps(config, indent=2), encoding="utf-8")
    source = Path(__file__).with_name("pipeline.py").read_text(encoding="utf-8")
    (folder / "pipeline_steps.py").write_text(source, encoding="utf-8")
    (folder / "train.py").write_text(TRAIN_SCRIPT, encoding="utf-8")


def predict(project, data_path):
    """Score new rows with the saved pipeline. Raw columns go in; preparation happens inside."""
    path = project.folder / "export" / "model.joblib"
    if not path.exists():
        raise ValueError("No model yet. Finish the evaluation stage first.")
    saved = joblib.load(path)  # only ever loads the file this project wrote itself
    pipeline, config = saved["pipeline"], saved["config"]
    frame = pd.read_csv(data_path)
    result = frame.copy()
    if config["task"] == "binary":
        probability = pipeline.predict_proba(frame)[:, 1]
        result["probability"] = probability.round(4)
        result["flagged"] = probability >= config["threshold"]
    else:
        result["prediction"] = pipeline.predict(frame)
    return result


def export(project, final_outcome):
    folder = project.folder / "export"
    history = dict(project.state["history"])
    entries = [*history.values(), {"title": "Explain and recommend", "findings": [], "decisions": [],
                                   "outcome": asdict(final_outcome)}]

    lines = [f"# Project report: predicting '{project.values['target']}'", ""]
    notes = ["# Interview notes", "",
             "Cover the answers, say yours out loud, then compare. Use your own words in an interview.", ""]
    for number, entry in enumerate(entries, start=1):
        lines += [f"## {number}. {entry['title']}", ""]
        for decision in entry["decisions"]:
            chosen = decision.get("label", decision["chosen"])
            if isinstance(chosen, list):
                chosen = ", ".join(map(str, chosen)) or "none"
            changed = "" if decision["chosen"] == decision["recommended"] else " (you overrode the recommendation)"
            lines.append(f"- **{decision['prompt']}** {chosen}{changed}")
        lines += [f"- {text}" for text in entry["outcome"]["done"]]
        lines.append("")
        for question, answer in entry["outcome"]["interview"]:
            notes += [f"## {question}", "", answer, ""]

    notes += ["# Concept questions from this project", ""]
    for entry in entries:
        for quiz in entry["outcome"]["quiz"]:
            notes += [f"**{quiz['question']}**", "", f"{quiz['options'][quiz['answer']]}. {quiz['explanation']}", ""]

    (folder / "report.md").write_text("\n".join(lines), encoding="utf-8")
    (folder / "interview_notes.md").write_text("\n".join(notes), encoding="utf-8")
