import os
import shutil
import tempfile
from pathlib import Path
import json

from mlos.sdk.project import MLProject
from mlos.experiment.tracker import ExperimentTracker

def main():
    temp_dir = Path(tempfile.mkdtemp())
    try:
        # Create small dataset
        dataset_path = temp_dir / "sample.csv"
        dataset_path.write_text("feature_1,feature_2,label\n1,2,0\n3,4,1\n5,6,0\n7,8,1\n", encoding="utf-8")
        
        project = MLProject(
            dataset_path=str(dataset_path),
            target_column="label",
            project_path=str(temp_dir),
            name="IntegrationProject",
            goal="Verify HPO Trials",
        )
        
        # Execute AutoML search
        print("Executing AutoML search...")
        session = project.run()
        print("AutoML search completed.")
        
        # Verify tracker file exists
        tracker = ExperimentTracker(temp_dir)
        experiments = tracker.list_experiments()
        
        print(f"Total experiments: {len(experiments)}")
        assert len(experiments) >= 1, "Should have logged at least one experiment"
        
        exp = experiments[0]
        print(f"Logged experiment ID: {exp['experiment_id']}")
        print(f"Selected model: {exp['selected_model']}")
        
        # Verify candidate_trials is present and non-empty
        assert "candidate_trials" in exp, "candidate_trials key missing"
        trials = exp["candidate_trials"]
        print(f"Total candidate trials evaluated: {len(trials)}")
        assert len(trials) > 0, "No trials were saved"
        
        # Check trial fields
        for t in trials:
            print(f"Trial Model: {t['model_name']} | Status: {t['status']} | Rank: {t['rank']} | Selected: {t['selected']}")
            assert "trial_id" in t
            assert "estimator_class" in t
            assert "metric" in t
            assert "score" in t
            assert "cv_mean" in t
            assert "cv_std" in t
            assert "cv_scores" in t
            assert "parameters" in t
            assert "duration_seconds" in t
            
        print("Verification SUCCESS: experiments.json contains rich structured candidate trials.")
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)

if __name__ == "__main__":
    main()
