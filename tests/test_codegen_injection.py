import ast

import numpy as np
import pandas as pd

from mlos.sdk.project import MLProject


def hostile(prefix):
    # Tries to break out of quotes, brackets and comments to call PWNED().
    return f"{prefix}\"']]\nPWNED()\n#"


def test_column_names_never_become_code(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    rng = np.random.default_rng(0)
    number = rng.normal(size=120)
    number[:5] = np.nan
    target = hostile("target")
    frame = pd.DataFrame({
        hostile("number"): number,
        hostile("category"): ["a", "b", "c"] * 40,
        target: ["No", "Yes"] * 60,
    })
    frame.to_csv(tmp_path / "data.csv", index=False)

    MLProject(
        dataset_path=str(tmp_path / "data.csv"), target_column=target, project_path=str(tmp_path)
    ).run()

    tree = ast.parse((tmp_path / "artifacts" / "pipeline.py").read_text(encoding="utf-8"))
    assert not [n for n in ast.walk(tree) if isinstance(n, ast.Name) and n.id == "PWNED"]
