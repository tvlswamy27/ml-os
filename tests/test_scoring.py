import json

import numpy as np
import pandas as pd
import pytest

from mlos.domain.models.model_result import ModelResult
from mlos.sdk.project import MLProject


def run_project(tmp_path, target_values):
    rng = np.random.default_rng(0)
    x1 = rng.normal(size=len(target_values))
    frame = pd.DataFrame({"x1": x1, "x2": rng.normal(size=len(x1)), "target": target_values})
    frame.to_csv(tmp_path / "data.csv", index=False)
    project = MLProject(
        dataset_path=str(tmp_path / "data.csv"), target_column="target", project_path=str(tmp_path)
    )
    project.run()
    return json.loads((tmp_path / "artifacts" / "metrics.json").read_text())


@pytest.mark.parametrize("labels", [["No", "Yes"], [0, 1], ["a", "b", "c"], [1, 2, 3]])
def test_classification_reports_classification_metrics(tmp_path, monkeypatch, labels):
    monkeypatch.chdir(tmp_path)
    values = [labels[i % len(labels)] for i in range(120)]
    assert set(run_project(tmp_path, values)) == {"accuracy", "precision", "recall"}


def test_regression_reports_regression_metrics(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    values = np.random.default_rng(1).normal(size=120)
    assert set(run_project(tmp_path, values)) == {"rmse", "r2"}


def test_lower_rmse_ranks_higher():
    good = ModelResult("a", "A", metrics={"rmse": 1.0}, cv_mean=1.0)
    bad = ModelResult("b", "B", metrics={"rmse": 9.0}, cv_mean=9.0)
    assert max([bad, good], key=lambda r: r.rank_score) is good
