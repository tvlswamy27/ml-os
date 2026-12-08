# ML-OS handoff (written 2026-12-08)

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
- Only the guided tests were rerun (11 passed), not the full suite. Needs `python-docx` installed.

## Pending
1. Owner to try the page and give feedback on wording, pace, colours and explanation depth. Start a NEW project (ones begun earlier keep the old decisions).
2. Left uncommitted on purpose: `churn-prediction/`, `customer-churn-prediction/`, `.gemini/test_cache_service/`.

## Known limits
- The step after "Features" can take about 30 seconds (model training).
- Explanations are pre-written; no free follow-up questions.
- CSV only (5 MB), no time-based split, no tuning, no deployment or monitoring stages.
- Hosting for others needs HTTPS and rate limits on sign-in and training.

## Open issues in the older parts (see `REDESIGN_PLAN.md`)
- `POST /api/projects/suggest-name` needs no login (spends the OpenAI key if set).
- Old project API lets signed-in users point at arbitrary server folders; run status is not checked against the project.
- Old exported pipeline differs from the winning model, leaks data, and saves the model without preprocessing; `deployment.zip` is fake.
- Old workspace web pages are deleted, but their backend API remains (see the two items above). Old engine, Flask UI and unlinked web pages (Features, About, HowItWorks, Pricing, Docs) still present.
