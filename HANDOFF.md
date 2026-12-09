# PrismPath (formerly ML-OS) handoff (written 2026-12-08)

## The project
- Location: `Desktop\Fun\ml-os`. Python ML engine and CLI (`mlos`), FastAPI backend with accounts, React web app, plus a legacy Flask UI.
- Core idea (from `framework/` docs and the owner): take a person through a whole data science project, pause at each stage, explain what and why, so they learn it and can answer interview questions. Others may use it later, not only the owner.
- UI wishes: beautiful, animated, light (no dark mode), a unique colour per stage.

## Run it
- From `ml-os`: `.\.venv\Scripts\python -m uvicorn mlos.ui.api.main:app --port 8000`, then open http://localhost:8000/guide (use `localhost`, not 127.0.0.1).
- After web changes: `npm run build` in `web`. After Python changes: restart the server.
- Tests: copy `mlos`, `tests`, `pyproject.toml` to a temporary folder and run pytest there with `PYTHONPATH` set to it (keeps test output out of the repo). The full suite takes about 10 minutes.

## Done
All committed on branch `web-redesign` (nothing pushed):
- Step-based web workflow, password reset hardening, `REDESIGN_PLAN.md` (audit).
- Model scoring bug fix.
- Code-injection fix in the code generator.
- Guided nine-stage flow: `mlos/guided/`, `mlos guide` CLI, `/api/guided`, web page `web/src/pages/guide/`, tests.
- Latest session, after testing with the owner's `churn_full_dataset.csv` (3018 rows):
  - Detects inconsistent category spellings and placeholder codes (9999); the saved model cleans new data the same way.
  - Uses a file's own train/test `split` column and never uses it as an input.
  - "Score a CSV" on the finished screen (predictions download).
  - Readable names in saved decisions; no server path shown; recommendation included in the report.
  - Each stage is computed once and saved (shorter waits).
  - Taller findings list with highlighted problems; button spacing.
  - Added the missing `python-multipart` dependency.

## Verification state
- Browser run with the dataset passed: upload, nine stages, quizzes, six downloads, scoring new rows, reopen, redo, mobile width. Result: linear model, test recall 75%, precision 50%, ROC AUC 0.85.
- Full suite: 276 of 282 passed. The 6 failures (a since-corrected test, and 5 because the test copy lacked `playground/`) all passed on rerun. Copy `playground/` too when testing.

## Added later on 2026-12-08
- Title and problem asked before stage 1; report and interview notes are Word files.
- Home and sign-in pages use the guide theme; sign-in lands on `/guide`; `/workspace` redirects there.
- My projects button and Back/Next arrows in the guide (not yet clicked through). Needs `python-docx` installed.

## Pending
1. Owner to try the page and give feedback on wording, pace, colours and explanation depth. Start a NEW project (ones begun earlier keep the old decisions).
2. `churn-prediction/`, `customer-churn-prediction/` and `.gemini/` are local only and ignored by Git.

## Added on 2026-12-09: all problem types
- Stage 1 chooses a goal (`predict`, `forecast`, `cluster`, `anomaly`, `reduce`); `mlos/guided/flows.py` maps goal to stages.
  New modules: `unsupervised.py`, `forecast.py` (stages), `timeseries.py` (models, exported as `timeseries_steps.py`), `lessons_goals.py`.
- `pipeline.py` gained date and text handling and the unsupervised estimators. `Project.stages()` replaces the global `STAGES`.
- Tests: `tests/test_goals.py` (all goals, API, dates/text). Run with `.venv` and `PYTHONPATH=.`
- Not browser-tested end to end; charts were checked with a static render. Please click through each goal once.
- Still not covered: images, audio, deep learning, recommenders, survival analysis, multi-label, tuning, outside factors in forecasts.

## Known limits
- The step after "Features" can take about 30 seconds (model training).
- Explanations are pre-written; no free follow-up questions.
- CSV only (5 MB), no tuning, no deployment or monitoring stages. Cross-validation inside a time-based split is still shuffled.
- Hosting for others needs HTTPS and rate limits on sign-in and training.

## Open issues in the older parts (see `REDESIGN_PLAN.md`, written before the removal)
- Old web workspace and its project API are removed (full suite: 258 passed). The database still has the unused workspace tables.
- Old exported pipeline (command-line engine) differs from the winning model, leaks data, and saves the model without preprocessing; `deployment.zip` is fake.
- Old engine, Flask UI and unlinked web pages (Features, About, HowItWorks, Pricing, Docs) still present.
