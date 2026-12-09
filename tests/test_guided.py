import subprocess
import sys

import joblib
import numpy as np
import pandas as pd
import pytest

from mlos.guided import report, terminal
from mlos.guided.project import Project


def make_data(tmp_path, kind):
    rng = np.random.default_rng(0)
    n = 300
    tenure = rng.integers(0, 60, n)
    calls = rng.integers(0, 8, n)
    plan = rng.choice(["monthly", "yearly"], n)
    signal = calls * 0.7 - tenure * 0.05 + (plan == "monthly") + rng.normal(size=n)
    frame = pd.DataFrame({"customer_id": [f"C{i}" for i in range(n)], "tenure": tenure, "calls": calls, "plan": plan})
    frame.loc[:9, "plan"] = None
    if kind == "binary":
        frame["churn"] = np.where(signal > np.median(signal), "Yes", "No")
    elif kind == "multiclass":
        frame["churn"] = pd.qcut(signal, 3, labels=["low", "mid", "high"]).astype(str)
    else:
        frame["churn"] = signal * 10
    path = tmp_path / "data.csv"
    frame.to_csv(path, index=False)
    return path


def finish(project):
    while project.current_stage() is not None:
        project.submit()


@pytest.mark.parametrize("kind", ["binary", "multiclass", "regression"])
def test_full_project(tmp_path, kind):
    data = make_data(tmp_path, kind)
    folder = tmp_path / "project"
    finish(Project.create(folder, data))

    project = Project(folder)  # reload: everything must survive a restart
    values = project.values
    assert values["task"] == kind
    assert "customer_id" not in values["config"]["numeric"] + values["config"]["categorical"]
    better = values["metrics"][values["metric"]]
    baseline = values["scores"]["baseline"][0]
    assert better < baseline if kind == "regression" else better > baseline
    for name in ("report.docx", "interview_notes.docx", "model.joblib"):
        assert (folder / "export" / name).exists()

    # The saved model works on raw rows and reproduces the reported test score.
    predictions = report.predict(project, data)
    if kind == "binary":
        test = predictions.loc[values["test_rows"]]
        caught = test[test["churn"] == "Yes"]["flagged"].mean()
        assert caught == pytest.approx(values["metrics"]["recall"], abs=1e-3)
    else:
        assert "prediction" in predictions

    subprocess.run([sys.executable, str(folder / "export" / "train.py")], check=True, capture_output=True)
    assert joblib.load(folder / "export" / "model.joblib")["config"]["task"] == kind


def test_test_rows_never_reach_training_decisions(tmp_path):
    project = Project.create(tmp_path / "p", make_data(tmp_path, "binary"))
    for _ in range(4):
        project.submit()
    before = project.current_step()
    # Corrupting only the test rows must not change anything the preparation stage reports.
    project.data.loc[project.values["test_rows"], "calls"] = 10**9
    project._step = None
    assert project.current_step() == before


def test_go_back_and_invalid_choice(tmp_path):
    project = Project.create(tmp_path / "p", make_data(tmp_path, "binary"))
    with pytest.raises(ValueError):
        project.submit({"target": "nope"})
    finish(project)
    project.go_back("model")
    assert project.current_stage().key == "model"
    assert any("already been used" in f for f in (project.submit(), project.current_step())[1].findings)


def test_terminal_pauses_and_resumes(tmp_path, monkeypatch, capsys):
    project = Project.create(tmp_path / "p", make_data(tmp_path, "binary"))
    answers = iter(["", "", "2", "", "q"])  # accept goal, accept target, answer quiz, next stage, quit
    monkeypatch.setattr("builtins.input", lambda _: next(answers))
    terminal.run(project)
    assert Project(tmp_path / "p").current_stage().key == "task"
    assert project.state["quiz"]["problem"] == [True]
    assert "Why:" in capsys.readouterr().out


def messy_csv(path):
    """Churn-like data with the faults seen in real files."""
    rng = np.random.default_rng(3)
    n = 300
    contract = rng.choice(["Monthly", "Yearly"], n).astype(object)
    contract[:12] = "monthly"
    usage = rng.uniform(1, 100, n).round(1)
    usage[:6] = 9999
    churn = ((contract != "Yearly") & (rng.random(n) < 0.6)).astype(int)
    frame = pd.DataFrame({"contract": contract, "usage_gb": usage, "churn": churn,
                          "split": np.where(np.arange(n) % 4 == 0, "test", "train")})
    frame.to_csv(path, index=False)
    return frame


def test_messy_values_and_file_split_are_handled(tmp_path):
    frame = messy_csv(tmp_path / "messy.csv")
    project = Project.create(tmp_path / "p", tmp_path / "messy.csv")
    while project.current_stage():
        project.submit()

    assert project.values["spellings"]["contract"]["monthly"] == "Monthly"
    assert project.values["placeholders"] == {"usage_gb": [9999]}
    assert project.values["test_rows"] == list(frame.drop_duplicates().query("split == 'test'").index)
    config = project.values["config"]
    assert "split" not in config["numeric"] + config["categorical"]

    # The saved model cleans new data the same way: a variant spelling and a code change nothing.
    rows = pd.DataFrame({"contract": ["monthly", "Monthly", "Monthly", "Monthly"],
                         "usage_gb": [50, 50, 9999, np.nan]})
    rows.to_csv(tmp_path / "new.csv", index=False)
    probability = report.predict(project, tmp_path / "new.csv")["probability"]
    assert probability[0] == probability[1]
    assert probability[2] == probability[3]
