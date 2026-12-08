"""Files a finished project leaves behind: model, retraining script, report and interview notes."""

import json
import re
from dataclasses import asdict
from pathlib import Path

import joblib
import pandas as pd
from docx import Document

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
    report.add_paragraph(text(f"Predicted column: {project.values['target']}"))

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
