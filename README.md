# PrismPath

The command and Python package are still called `mlos`.

**PrismPath** is a local-first ML engineering operating system designed around explainable, structured ML workflows. Rather than functioning as a black-box AutoML library, PrismPath acts as a cognitive engineering hub to orchestrate, optimize, and generate reproducible ML pipelines.

---

## Architecture

PrismPath coordinates operations using the following core layers:

1. **ProjectMemory (Blackboard)**: The central state storage system and single source of truth (`.mlos/project_config.yaml`). It records session-by-session execution histories, planning facts, datasets, and reflection feedbacks.
2. **MLOSEngine**: The main engine coordinating the execution lifecycle across templated subsystems.
3. **WorkflowEngine**: Sequentially coordinates stages (Analysis, Feature Selection, Plan, Decision, Generate, Execute, Evaluation, Reflect, Learn, Knowledge).
4. **Command Line Interface (CLI)**: Command-line interface (`mlos`) for workflow execution, diagnostics, learning, and local configuration management.
5. **Studio Workspace**: A Flask and Vanilla JS web console presenting visual dashboards for dataset analysis, target distributions, pipeline runs, and side-by-side model experiment comparisons.

---

## Key Capabilities

* **Dataset Audit & Analysis**: Deep profiling (missingness, uniqueness, datatypes, anomalies, target leakage, imbalance).
* **Feature Selection & Engineering**: Identifies redundant feature groups, multicorrelation, and computes Variance Inflation Factors (VIF).
* **Meta Reasoning & Planning**: Declares hypotheses and builds topological execution schedules.
* **Dynamic Pipeline Compilation**: Automatically assembles and packages preprocessing and model code blocks into standalone scripts.
* **AutoML Battle & Optimization**: Performs cross-validated model selections across baseline model topologies.
* **Reflection & Knowledge Capture**: Automatically logs execution results and updates rule repositories for future optimizations.

---

## Installation

Install the package locally in editable mode:

```powershell
pip install -e .
```

---

## Guided project (learn as you build)

```powershell
mlos guide my_project --data churn.csv
```

PrismPath walks through nine stages: problem, task and metric, data, test split, preparation, features,
models, evaluation and recommendation. At each one it explains the idea, shows what it found,
recommends a decision and waits for yours, then asks a question to check understanding. It finishes
with a report and interview notes (Word), a retraining script and a model (`--predict new.csv`).

**In the browser:** build the web app once, start the server, and open http://localhost:8000/guide
(use `localhost`, not `127.0.0.1`, so the login cookie works):

```powershell
cd web; npm install; npm run build; cd ..
python -m uvicorn mlos.ui.api.main:app --port 8000
```

Currently CSV files, classification and regression. Deployment and monitoring are not built yet.

---

## Basic CLI Usage

Initialize a new project workspace:
```powershell
mlos init
```

Analyze a dataset:
```powershell
mlos analyze --dataset playground/sample.csv --target target_col
```

Run AutoML pipeline execution:
```powershell
mlos run --dataset playground/sample.csv --target target_col
```

Check the integrity of the environment:
```powershell
mlos doctor
```

Examine tracked experiments:
```powershell
mlos experiments list
```

---

## Launching the Studio Web UI

To start the local web console workspace, execute:

```powershell
mlos ui
```

Or run the server module directly:

```powershell
python mlos/ui/app.py
```

Open your browser to `http://127.0.0.1:5000` to interact with the dashboard.

---

## Running the Test Suite

Run unit and integration tests using `pytest`:

```powershell
pytest -q
```
