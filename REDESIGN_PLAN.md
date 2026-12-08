# ML-OS: audit findings and redesign plan

Date: 2026-12-08

## 1. Findings

"Reproduced" means I ran it. "Code" means I read it but did not run it.

### The core flow gives wrong results

| # | Problem | Where | Evidence |
|---|---|---|---|
| 1 | Classification runs are scored as regression, because `"Binary Classification"` is compared to `"classification"`. With text labels (Yes/No) the run crashes. With 0/1 labels it "succeeds" and reports RMSE 0.57 and R² -0.35. | `domain/services/assembly_service.py` | Reproduced |
| 2 | The exported `pipeline.py` does not match the model that won the search. Search uses one set of preprocessing, the export rebuilds another from separate rules. The ID column `customer_id` is fed to the exported model as a feature. | `generator/`, `automl/preprocessing_planner.py` | Reproduced |
| 3 | Data leakage: imputers, scalers and encoders are fitted on all rows before splitting. | same, and `automl/orchestrator.py` | Code |
| 4 | The reported CV score is for the untuned model, but the tuned model is the one kept. | `automl/orchestrator.py` | Code |
| 5 | The number of tuning trials equals the number of parameters, not the trial budget. The "Optuna" option is just random search. | `automl/hpo_engine.py` | Code |
| 6 | `deployment.zip` is a text file saying "Package content placeholder", registered as a deployment package. Without a target, a score of 0.80 is made up. | `engine/engine.py`, `automl/orchestrator.py` | Code |
| 7 | The exported model is saved without its preprocessing, so it cannot predict on new raw data. | `assembly_service.py` | Code |

All 265 tests pass despite finding 1, so no test checks that a classification run produces classification metrics.

### Security

| # | Problem | Evidence |
|---|---|---|
| 8 | A crafted CSV column name becomes Python code in `pipeline.py`, which the server then executes. Anyone who can upload a file can run code on the machine. | Reproduced (code generated and inspected, not executed) |
| 9 | A project path may be any folder under the server user's home, including another user's project. Dataset paths may be absolute, so other files there can be read as data. | Code |
| 10 | `POST /api/projects/suggest-name` needs no login and can spend your OpenAI key. | Code |
| 11 | Run status and event endpoints do not check that the run belongs to the project. | Code |
| 12 | No upload size limit; uploads overwrite existing files such as `pipeline.py`. No login rate limit. The session cookie is never marked secure. | Code |

### Reliability and upkeep

- Run state lives in memory: one run at a time for the whole server, lost on restart.
- Workspace member management has no route in the new web app.
- Two web apps (Flask and FastAPI + React) are maintained side by side.
- About 32,000 lines of Python. `adaptive_planning` and `plugins` are imported by nothing else. Planning, feature intelligence, meta-reasoning, learning and knowledge are not part of the web run.
- Generated project folders, model files and empty documents clutter the repository root.

## 2. Redesign

### The product in one sentence

Give it a CSV and a target column; get an honest score, a model that predicts on new data, a script that reproduces it, and a plain explanation of each choice.

### Principles

1. **One pipeline object.** The thing that is cross-validated is the thing that is saved and exported. This removes findings 2, 3, 4 and 7.
2. **Never build code from data.** `pipeline.py` is a fixed template that reads a JSON config. This removes finding 8.
3. **One source of truth for the problem type**, an enum rather than free-text strings. This removes finding 1.
4. **No placeholders.** If something is not built, it is not shown.
5. **Local and single-user first.** The README already says "local-first".

### Target structure

```
mlos/
  data.py        load, profile, validate
  plan.py        choose preprocessing and candidates, each with a reason
  train.py       sklearn Pipeline, nested CV or held-out test, tuning
  report.py      metrics, importance, explanation
  export.py      model.joblib (full pipeline), config.json, pipeline.py
  store.py       SQLite: projects, runs, results
  api.py         FastAPI, a thin layer over the above
  cli.py         the same functions from the terminal
web/             React: Data -> Review plan -> Train -> Results
```

A realistic size is 3,000 to 5,000 lines. This is an estimate.

### Keep, rewrite, remove

| Keep | Rewrite | Remove |
|---|---|---|
| Dataset analyzer | Training and tuning | Flask UI |
| Model catalog | Export and code generation | Meta-reasoning, learning, knowledge, reflection subsystems |
| Leaderboard and explainer | Run tracking (SQLite) | Accounts, workspaces, roles, password reset |
| React components and the new step flow | API layer | Unused pages, placeholder docs, generated folders |

Removing accounts deletes work you have done, including the reset fixes from today. If other people will use a shared server, keep accounts and fix findings 9 to 12 instead.

An optional LLM explanation can come back later as one small module.

## 3. Plan

Rebuild inside the same repository, replacing one part at a time. Do not start from an empty folder.

| Phase | Work | Done when |
|---|---|---|
| 0. Save and stop the bleeding | Commit current work. Fix findings 1, 8, 10. | Churn sample runs and reports accuracy; a hostile column name stays text. |
| 1. Honest core | New `data`, `plan`, `train`, `export`. End-to-end tests for binary, multiclass, regression, text labels, missing values. | Reloaded `model.joblib` predicts on raw rows and reproduces the reported score. |
| 2. Switch over | Point CLI and API at the new core. Move run state to SQLite. | Web flow works end to end and survives a server restart. |
| 3. Delete | Remove old engine, subsystems, Flask UI, and (if chosen) accounts. | No unused modules; README matches the product. |
| 4. Finish | Results page that explains the choices, `predict` command, one-command install, CI. | A new user gets from CSV to predictions without help. |

Keep a `legacy` tag before phase 3 so nothing is lost.

## 4. Decision needed

**Is ML-OS for one person on their own computer, or a shared server for a team?**
This plan assumes the first. It decides whether accounts are removed or hardened.
