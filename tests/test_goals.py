"""Goals beyond ordinary prediction: groups, unusual rows, fewer columns, forecasts, plus dates and text."""

import subprocess
import sys

import joblib
import numpy as np
import pandas as pd
import pytest

from mlos.guided import lessons, report
from mlos.guided.project import Project
from mlos.guided.stages import NONE


def blobs(tmp_path, with_reference=True):
    rng = np.random.default_rng(1)
    centres = [(0, 0, 0), (6, 6, 0), (0, 6, 6)]
    parts = [rng.normal(c, 0.8, (120, 3)) for c in centres]
    frame = pd.DataFrame(np.vstack(parts), columns=["age", "spend", "visits"])
    frame["segment"] = np.repeat(["a", "b", "c"], 120)
    frame["plan"] = rng.choice(["basic", "plus"], 360)
    frame["customer_id"] = [f"C{i}" for i in range(360)]
    path = tmp_path / "blobs.csv"
    frame.to_csv(path, index=False)
    return path


def outliers(tmp_path):
    rng = np.random.default_rng(2)
    normal = rng.normal(0, 1, (400, 4))
    odd = rng.normal(0, 1, (12, 4)) + rng.choice([-7, 7], (12, 4))
    frame = pd.DataFrame(np.vstack([normal, odd]), columns=["a", "b", "c", "d"])
    frame["is_fraud"] = [0] * 400 + [1] * 12
    path = tmp_path / "odd.csv"
    frame.sample(frac=1, random_state=0).reset_index(drop=True).to_csv(path, index=False)
    return path


def factors(tmp_path):
    rng = np.random.default_rng(3)
    latent = rng.normal(size=(300, 2))
    mix = rng.normal(size=(2, 6))
    frame = pd.DataFrame(latent @ mix + rng.normal(0, 0.1, (300, 6)), columns=list("abcdef"))
    path = tmp_path / "factors.csv"
    frame.to_csv(path, index=False)
    return path


def series(tmp_path, days=400):
    rng = np.random.default_rng(4)
    dates = pd.date_range("2022-01-01", periods=days, freq="D")
    weekly = 10 * np.sin(2 * np.pi * dates.weekday / 7)
    frame = pd.DataFrame({"date": dates.strftime("%Y-%m-%d"),
                          "sales": 100 + 0.1 * np.arange(days) + weekly + rng.normal(0, 2, days)})
    path = tmp_path / "sales.csv"
    frame.to_csv(path, index=False)
    return path


def run(project, answers=None):
    answers = answers or {}
    while (stage := project.current_stage()) is not None:
        project.submit(answers.get(stage.key))
    return project


def check_teaching(project):
    """Every stage of every goal has lessons, a story, simple wording and coached quizzes."""
    for key, entry in project.state["history"].items():
        for quiz in entry["outcome"]["quiz"]:
            coached = lessons.coach_quiz(quiz)
            assert "traps" in coached and "again" in coached, (key, quiz["question"])
            assert len(coached["traps"]) == len(quiz["options"])
            assert coached["traps"][quiz["answer"]] == ""


def walk(project, answers=None):
    """Run to the end like `run`, but also check what the learner would see at each stage."""
    answers = answers or {}
    while (stage := project.current_stage()) is not None:
        step = project.current_step()
        assert len(step.lesson) >= 2, stage.key
        assert all(s["title"] and s["text"] and s["example"] and s["simple"] for s in step.lesson), stage.key
        assert step.story and step.story["source"], stage.key
        for decision in step.decisions:
            assert all(o.hint for o in decision.options), (stage.key, decision.key)
        project.submit(answers.get(stage.key))
    check_teaching(project)
    return project


def test_clusters_are_found_and_reused(tmp_path):
    project = Project.create(tmp_path / "p", blobs(tmp_path))
    walk(project, {"problem": {"goal": "cluster", "target": "segment"}})
    values = project.values
    assert [s.key for s in project.stages()] == ["problem", "task", "data", "prepare", "model", "evaluate", "recommend"]
    assert values["task"] == "cluster" and values["target"] is None and values["reference"] == "segment"
    assert values["k"] == 3
    assert "segment" not in values["config"]["numeric"] + values["config"]["categorical"]
    assert values["metrics"]["silhouette"] > 0.5 and values["metrics"]["stability"] > 0.8
    assert any("adjusted Rand index" in line for line in project.state["history"]["evaluate"]["outcome"]["done"])
    assert values["plots"]["evaluate"]["points"] and values["plots"]["model"]["series"]

    folder = tmp_path / "p" / "export"
    results = pd.read_csv(folder / "results.csv")
    assert set(results["group"]) == {1, 2, 3} and len(results) == 360
    # Each true segment lands almost entirely in one group.
    purity = results.groupby("segment")["group"].agg(lambda g: g.value_counts(normalize=True).iloc[0]).min()
    assert purity > 0.95

    scored = report.predict(project, tmp_path / "blobs.csv")
    assert list(scored["group"]) == list(results["group"])
    subprocess.run([sys.executable, str(folder / "train.py")], check=True, capture_output=True)
    assert (folder / "retrained_pipeline.joblib").exists()
    assert joblib.load(folder / "model.joblib")["config"]["goal"] == "cluster"


def test_no_clear_groups_is_called_out(tmp_path):
    rng = np.random.default_rng(5)
    pd.DataFrame(rng.uniform(size=(300, 3)), columns=["x", "y", "z"]).to_csv(tmp_path / "noise.csv", index=False)
    project = Project.create(tmp_path / "p", tmp_path / "noise.csv")
    for _ in range(4):
        project.submit({"goal": "cluster", "target": NONE} if project.current_stage().key == "problem" else None)
    assert any(f.startswith("WARNING") for f in project.current_step().findings)


def test_anomalies_use_a_reference_column_only_for_checking(tmp_path):
    project = Project.create(tmp_path / "p", outliers(tmp_path))
    walk(project, {"problem": {"goal": "anomaly", "target": "is_fraud"}, "task": {"share": "0.05"}})
    values = project.values
    assert values["reference"] == "is_fraud" and "is_fraud" not in values["config"]["numeric"]
    assert values["metrics"]["recall"] >= 0.9
    results = pd.read_csv(tmp_path / "p" / "export" / "results.csv")
    flagged = results[results["is_anomaly"]]
    assert flagged["is_fraud"].mean() > 0.4 and flagged["reason"].str.len().gt(0).all()
    new = pd.DataFrame({"a": [0, 9], "b": [0, -9], "c": [0, 9], "d": [0, 9]})
    new.to_csv(tmp_path / "new.csv", index=False)
    assert list(report.predict(project, tmp_path / "new.csv")["is_anomaly"]) == [False, True]


def test_anomalies_without_labels_are_compared_by_stability(tmp_path):
    frame = pd.read_csv(outliers(tmp_path)).drop(columns="is_fraud")
    frame.to_csv(tmp_path / "nolabel.csv", index=False)
    project = walk(Project.create(tmp_path / "p", tmp_path / "nolabel.csv"),
                   {"problem": {"goal": "anomaly", "target": NONE}})
    assert project.values["metric"] == "stability" and project.values["reference"] is None
    assert "stability" in project.values["metrics"]


def test_dimension_reduction_keeps_the_variance_it_promises(tmp_path):
    project = walk(Project.create(tmp_path / "p", factors(tmp_path)), {"problem": {"goal": "reduce", "target": NONE}})
    values = project.values
    assert values["components"] == 2  # two hidden factors drive six columns
    assert values["metrics"]["explained_variance"] > 0.95
    results = pd.read_csv(tmp_path / "p" / "export" / "results.csv")
    assert {"component_1", "component_2"} <= set(results.columns)
    assert list(report.predict(project, tmp_path / "factors.csv").filter(like="component_").columns) == ["component_1", "component_2"]


def test_forecast_beats_naive_and_forecasts_the_future(tmp_path):
    project = walk(Project.create(tmp_path / "p", series(tmp_path)), {"problem": {"goal": "forecast", "target": "sales"}})
    values = project.values
    assert [s.key for s in project.stages()][1:] == ["task", "data", "split", "features", "model", "evaluate", "recommend"]
    assert values["freq"] == "D" and values["period"] == 7
    assert values["model"] in ("seasonal_naive", "linear", "gradient_boosting")
    assert values["metrics"]["mase"] < 1.0, "the model must beat a naive forecast on a strongly seasonal series"
    assert len(values["future"]) == values["horizon"]
    assert values["future"][0][0] == "2023-02-05"  # the day after the last date

    folder = tmp_path / "p" / "export"
    forecast = pd.read_csv(folder / "results.csv")
    assert len(forecast) == values["horizon"] and (forecast["rough_low"] < forecast["rough_high"]).all()
    assert values["plots"]["evaluate"]["series"][0]["name"] == "Actual"
    # New, later history gives a forecast that continues from it.
    longer = pd.read_csv(tmp_path / "sales.csv").iloc[:-30]
    longer.to_csv(tmp_path / "shorter.csv", index=False)
    continued = report.predict(project, tmp_path / "shorter.csv")
    assert str(continued["date"].iloc[0])[:10] == "2023-01-06"  # the day after the shorter file ends
    subprocess.run([sys.executable, str(folder / "train.py")], check=True, capture_output=True)


def test_forecast_needs_a_date_and_a_number(tmp_path):
    project = Project.create(tmp_path / "p", blobs(tmp_path))
    with pytest.raises(ValueError, match="date column"):
        project.submit({"goal": "forecast", "target": "spend"})
    with pytest.raises(ValueError, match="needs an answer"):
        project.submit({"goal": "predict", "target": NONE})
    with pytest.raises(ValueError, match="exactly two values"):
        project.submit({"goal": "anomaly", "target": "segment"})


def test_old_route_is_unchanged_and_go_back_to_problem_switches_goal(tmp_path):
    data = factors(tmp_path)
    project = Project.create(tmp_path / "p", data)
    project.submit({"goal": "reduce", "target": NONE})
    assert len(project.stages()) == 7
    project.go_back("problem")
    assert project.current_stage().key == "problem"
    project.submit({"goal": "predict", "target": "f"})
    assert len(project.stages()) == 9 and project.values["goal"] == "predict"


def test_dates_text_and_time_split_in_ordinary_prediction(tmp_path):
    rng = np.random.default_rng(6)
    n = 400
    good, bad = ["great", "love", "fast", "perfect"], ["broken", "refund", "slow", "terrible"]
    label = rng.integers(0, 2, n)
    review = [" ".join(rng.choice(good if y else bad, 3)) + " thanks for the product and the service " + str(i) for i, y in enumerate(label)]
    frame = pd.DataFrame({
        "signup": pd.date_range("2021-01-01", periods=n, freq="D").strftime("%Y-%m-%d"),
        "review": review, "amount": rng.normal(50, 10, n), "happy": np.where(label == 1, "yes", "no")})
    frame.to_csv(tmp_path / "reviews.csv", index=False)
    project = Project.create(tmp_path / "p", tmp_path / "reviews.csv")
    project.submit({"goal": "predict", "target": "happy"})
    run(project)
    config = project.values["config"]
    assert config["dates"] == ["signup"] and config["texts"] == ["review"]
    assert "review" not in config["categorical"]
    # Time-based split: every test row is later than every training row.
    test = frame.loc[project.values["test_rows"], "signup"]
    train = frame.drop(index=project.values["test_rows"])["signup"]
    assert test.min() > train.max()
    assert project.values["metrics"]["roc_auc"] > 0.95  # the words carry the answer
    scored = report.predict(project, tmp_path / "reviews.csv")
    assert "probability" in scored
    check_teaching(project)


def test_api_serves_goal_stages_plots_and_results(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient

    from mlos.ui.api.main import app
    from mlos.ui.api.routers.auth import get_current_user

    monkeypatch.setenv("MLOS_GUIDED_DIR", str(tmp_path / "store"))
    app.dependency_overrides[get_current_user] = lambda: type("User", (), {"id": 9})()
    try:
        client = TestClient(app)
        data = blobs(tmp_path)
        with open(data, "rb") as handle:
            view = client.post("/api/guided/projects", data={"title": "Segments", "problem": "Find customer types"},
                               files={"file": ("blobs.csv", handle, "text/csv")}).json()
        assert view["goal"] == "predict" and len(view["stages"]) == 9  # the usual route until a goal is chosen
        base = f"/api/guided/projects/{view['id']}"
        choices = {"problem": {"goal": "cluster", "target": NONE}}
        while view["current"]:
            response = client.post(f"{base}/submit", json={"stage": view["current"], "choices": choices.get(view["current"], {})})
            assert response.status_code == 200, response.text
            view = response.json()
        assert view["goal"] == "cluster" and len(view["stages"]) == 7
        assert view["plots"]["evaluate"]["kind"] == "scatter" and view["plots"]["model"]["kind"] == "lines"
        assert view["importance_label"].startswith("What separates")
        assert client.get(f"{base}/download/results.csv").status_code == 200
        assert client.get(f"{base}/download/timeseries_steps.py").status_code == 404  # only forecasts have it
        with open(data, "rb") as handle:
            scored = client.post(f"{base}/predict", files={"file": ("blobs.csv", handle, "text/csv")})
        assert scored.status_code == 200 and "group" in scored.text.splitlines()[0]
        listed = client.get("/api/guided/projects").json()
        assert listed[0]["done"] == listed[0]["total"] == 7
    finally:
        app.dependency_overrides.pop(get_current_user, None)


def test_day_first_dates_in_a_monthly_file_are_read_as_months(tmp_path):
    """01/02/2015 style dates look the same either way round for a monthly file; the spacing tells them apart."""
    from mlos.guided import timeseries
    from mlos.guided.pipeline import parse_dates

    dates = pd.date_range("2015-01-01", periods=48, freq="MS")
    text = pd.Series(dates.strftime("%d/%m/%Y"))
    assert list(parse_dates(text)) == list(dates)
    assert list(timeseries.parse_dates(text)) == list(dates)
    assert timeseries.guess_frequency(parse_dates(text)) == "MS"
    # Unambiguous cases and ISO dates are unaffected, and bad values become missing.
    assert parse_dates(pd.Series(["13/02/2015", "01/03/2015"])).dt.month.tolist() == [2, 3]
    assert parse_dates(pd.Series(["02/13/2015", "03/01/2015"])).dt.month.tolist() == [2, 3]
    assert parse_dates(pd.Series(["2015-02-01", "oops"])).isna().tolist() == [False, True]
