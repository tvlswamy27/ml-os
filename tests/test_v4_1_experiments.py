import pytest
from dataclasses import asdict
from pathlib import Path
import json
from datetime import datetime, timedelta
from mlos.experiment.tracker import ExperimentTracker, ExperimentRecord, ExperimentTrial


def test_experiment_trial_serialization():
    trial = ExperimentTrial(
        trial_id="t-1",
        model_name="RandomForest",
        estimator_class="sklearn.ensemble.RandomForestClassifier",
        metric="accuracy",
        score=0.95,
        cv_mean=0.95,
        cv_std=0.01,
        cv_scores=[0.94, 0.96],
        parameters={"n_estimators": 100},
        rank=1,
        status="SUCCESS",
        selected=True,
        duration_seconds=0.5,
    )
    d = asdict(trial)
    assert d["trial_id"] == "t-1"
    assert d["parameters"]["n_estimators"] == 100
    assert d["cv_scores"] == [0.94, 0.96]

def test_experiment_record_backward_compatibility(tmp_path):
    # Save old-style experiments json (no candidate_trials)
    old_data = {
        "exp-1": {
            "experiment_id": "exp-1",
            "name": "exp-1",
            "timestamp": "2026-08-20T10:00:00Z",
            "dataset_fingerprint": "fingerprint123",
            "problem_type": "binary_classification",
            "pipeline_id": "pipe-1",
            "selected_model": "RandomForest",
            "candidate_models": ["RandomForest"],
            "hyperparameters": {},
            "metrics": {"accuracy": 0.92},
            "cv_scores": [0.92],
            "training_time_s": 0.5,
            "prediction_time_s": 0.01,
            "memory_usage_mb": 50.0,
            "feature_importance": {},
            "artifacts": {},
            "environment": {},
            "status": "SUCCESS"
        }
    }
    experiments_file = tmp_path / ".mlos" / "experiments" / "experiments.json"
    experiments_file.parent.mkdir(parents=True, exist_ok=True)
    experiments_file.write_text(json.dumps(old_data), encoding="utf-8")

    tracker = ExperimentTracker(tmp_path)
    records = tracker.list_experiments()
    assert len(records) == 1
    assert records[0]["experiment_id"] == "exp-1"
    assert "candidate_trials" not in records[0] or records[0]["candidate_trials"] == []

def test_multiple_candidates_persistence_and_ranking(tmp_path):
    tracker = ExperimentTracker(tmp_path)
    
    trials = [
        ExperimentTrial(
            trial_id="t-rf",
            model_name="Random Forest",
            estimator_class="sklearn.ensemble.RandomForestClassifier",
            metric="accuracy",
            score=0.95,
            cv_mean=0.95,
            cv_std=0.01,
            cv_scores=[0.94, 0.96],
            parameters={"n_estimators": 100},
            rank=1,
            status="SUCCESS",
            selected=True,
            duration_seconds=0.5
        ),
        ExperimentTrial(
            trial_id="t-lr",
            model_name="Logistic Regression",
            estimator_class="sklearn.linear_model.LogisticRegression",
            metric="accuracy",
            score=0.91,
            cv_mean=0.91,
            cv_std=0.02,
            cv_scores=[0.89, 0.93],
            parameters={"C": 1.0},
            rank=2,
            status="SUCCESS",
            selected=False,
            duration_seconds=0.2
        ),
        ExperimentTrial(
            trial_id="t-fail",
            model_name="Extra Trees",
            estimator_class="sklearn.ensemble.ExtraTreesClassifier",
            metric="accuracy",
            score=0.0,
            cv_mean=0.0,
            cv_std=0.0,
            cv_scores=[],
            parameters={},
            rank=3,
            status="FAILED",
            selected=False,
            duration_seconds=0.1,
            error="Mock failure exception"
        )
    ]
    
    rec = tracker.log_experiment(
        dataset_fingerprint="fp-123",
        problem_type="binary_classification",
        pipeline_id="pipe-rf",
        selected_model="Random Forest",
        candidate_models=["Random Forest", "Logistic Regression", "Extra Trees"],
        metrics={"accuracy": 0.95},
        cv_scores=[0.94, 0.96],
        training_time_s=0.5,
        prediction_time_s=0.01,
        memory_usage_mb=50.0,
        feature_importance={},
        artifacts={},
        hyperparameters={"n_estimators": 100},
        candidate_trials=trials
    )
    
    fetched = tracker.get_experiment(rec.experiment_id)
    assert fetched is not None
    assert len(fetched["candidate_trials"]) == 3
    assert fetched["candidate_trials"][0]["model_name"] == "Random Forest"
    assert fetched["candidate_trials"][0]["selected"] is True
    assert fetched["candidate_trials"][1]["rank"] == 2
    assert fetched["candidate_trials"][2]["status"] == "FAILED"
    assert fetched["candidate_trials"][2]["error"] == "Mock failure exception"
