# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

---

## [Unreleased]

### Added
- Guided projects choose a goal in stage 1: predict, forecast, find groups, spot unusual rows, or simplify columns.
  Each goal has its own stages, models, metrics, lessons, stories, quizzes and exports (`mlos/guided/flows.py`).
- Clustering (K-means, Gaussian mixture, hierarchical) compared by silhouette score and stability, with group profiles.
- Anomaly detection (z-score baseline, isolation forest, local outlier factor) with reasons for each flagged row; an
  optional reference column is used only to check the results.
- Dimensionality reduction (PCA) with a variance curve, loadings and reconstruction error.
- Forecasting (naive, seasonal naive, linear and boosted models on lags and calendar signals) with a time-ordered test
  set, rolling forecasts and a forecast file.
- Date columns become year, month and weekday features; free-text columns become TF-IDF word features; files with a
  date can be tested on their most recent rows.
- Line and scatter charts on the model and evaluation screens; goal-specific "use on new data" and downloads.

### Changed
- Stage 1 now asks for the goal as well as the target column (the target can be "None").
- Free-text and date columns are no longer dropped as identifiers; they are offered as features instead.

---

## [v3.6.0] - 2026-08-11

### Added
- AutoML Engine with model selection and cross-validation search strategies.
- Experiment Tracking system to log candidate models, hyperparameters, and evaluation metrics.
- Pipeline Persistence & Assembly services to compile preprocessing, scaling, and models into runnable Python scripts.
- ML-OS Studio Web UI dashboard (Flask app and Vanilla JS) with interactive visualization panels.

---

## [v3.0.0] - 2026-07-30

### Added
- Workflow execution command in CLI with comprehensive stages sequence.
- Advanced features classification, meta reasoning models, and state serialization.
- Enhanced test coverage for features intelligence and session persistence.

---

## [v2.1.0] - 2026-07-24

### Added
- ML-OS Core Kernel v1 stabilization.
- Initial Dataset Analyzer and ProjectTypeAnalyzer modules.
- Intelligence Engine and Decision Engine foundations.
- Workspace initialization and YAML blackboard state persistence.

---

## [v1.3.0] - 2026-07-18

### 🎉 Initial Stable Release

This marks the first stable release of **ML-OS (Machine Learning Operating System)**.

### Added

- Complete end-to-end Machine Learning engineering framework.
- 11 structured workflow modules.
- Project State architecture.
- Engineering blueprints and reusable artifacts.
- Deployment and Monitoring workflows.
- GitHub Review framework.
- Interview Preparation framework.
- Professional repository documentation.
- Architecture and workflow diagrams.
- MIT License.
- Contributing guidelines.

### Documentation

- Comprehensive README.
- Module documentation.
- Repository structure.
- Getting Started guide.

---

Future releases will be documented here.