import shutil
from pathlib import Path
import json
import pandas as pd
from sklearn.datasets import make_classification
from mlos.engine.engine import MLOSEngine
from mlos.experiment.tracker import ExperimentTracker

def main():
    print("=== STARTING PERSISTENCE VERIFICATION ===")
    project_dir = Path("playground") / "PersistenceVerifyProj"
    if project_dir.exists():
        shutil.rmtree(project_dir)
        
    project_dir.mkdir(parents=True, exist_ok=True)
    
    # 1. Create a dummy dataset
    X, y = make_classification(n_samples=50, n_features=5, n_classes=2, random_state=42)
    df = pd.DataFrame(X, columns=[f"feature_{i}" for i in range(5)])
    df["target"] = y
    
    dataset_path = project_dir / "dataset.csv"
    df.to_csv(dataset_path, index=False)
    print(f"Created dummy dataset at {dataset_path}")
    
    # 2. Run AutoML
    engine = MLOSEngine()
    engine.create_project(
        name="PersistenceVerifyProj",
        goal="Verify real candidate persistence",
        destination=str(project_dir)
    )
    
    print("Running AutoML search stage...")
    results, artifacts = engine.run_automl(
        str(dataset_path),
        target_column="target",
        output_dir=str(project_dir / "artifacts" / "automl"),
        experiment_id="verify-exp-1",
        workspace_root=project_dir
    )
    
    print(f"AutoML finished. Evaluated {len(results)} candidates.")
    assert len(results) > 0, "No results returned from AutoML orchestrator!"
    
    # 3. Check physical file exists and has correct json structure
    exp_file = project_dir / ".mlos" / "experiments" / "experiments.json"
    assert exp_file.exists(), "experiments.json was not created!"
    print(f"experiments.json verified at {exp_file}")
    
    with open(exp_file, "r", encoding="utf-8") as f:
        data = json.load(f)
        
    assert "verify-exp-1" in data, "verify-exp-1 not found in serialized data!"
    exp_data = data["verify-exp-1"]
    assert "candidate_trials" in exp_data, "candidate_trials key not found in experiments.json!"
    trials = exp_data["candidate_trials"]
    print(f"Found {len(trials)} candidate trials in experiments.json.")
    assert len(trials) == len(results), "Number of serialized trials does not match HPO results count!"
    
    # Verify trial properties
    trial = trials[0]
    required_keys = [
        "trial_id", "model_name", "estimator_class", "metric", 
        "score", "cv_mean", "cv_std", "cv_scores", 
        "parameters", "rank", "status", "selected", "duration_seconds"
    ]
    for key in required_keys:
        assert key in trial, f"Required key '{key}' missing from serialized trial!"
        
    print("Verified all structured properties in trial representation: OK")
    
    # 4. Restart Process & Read from Tracker
    print("Re-initializing ExperimentTracker with new instance to verify persistence...")
    tracker = ExperimentTracker(str(project_dir))
    records = tracker.list_experiments()
    assert len(records) == 1, "Failed to load experiment records after restart!"
    
    rec = records[0]
    assert rec["experiment_id"] == "verify-exp-1"
    assert len(rec["candidate_trials"]) == len(results)
    
    selected_count = sum(1 for t in rec["candidate_trials"] if t["selected"])
    assert selected_count == 1, f"Expected exactly 1 selected winning candidate, got {selected_count}!"
    print("Real persistence verification passed: SUCCESS!")
    
    # Clean up
    shutil.rmtree(project_dir)
    print("Cleaned up playground directories.")

if __name__ == "__main__":
    main()
