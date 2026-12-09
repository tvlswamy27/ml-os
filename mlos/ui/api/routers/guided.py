"""
Web API for guided projects.

Each user's projects live under their own folder. Clients only ever send a
project id (never a path), so one user cannot reach another's files.
"""

import io
import os
import re
import shutil
import tempfile
import threading
import uuid
from collections import defaultdict
from dataclasses import asdict
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel

from mlos.guided import lessons, report
from mlos.guided.project import STATE_FILE, Project
from mlos.guided.stages import NAMES

from .. import models
from .auth import get_current_user

router = APIRouter(prefix="/api/guided", tags=["guided"])

MAX_UPLOAD = 5 * 1024 * 1024
MAX_PROJECTS = 20
DOCUMENTS = ("report.docx", "interview_notes.docx")
DOWNLOADS = (*DOCUMENTS, "config.json", "train.py", "pipeline_steps.py", "timeseries_steps.py", "model.joblib", "results.csv")
_locks: dict[str, threading.Lock] = defaultdict(threading.Lock)


class Choices(BaseModel):
    stage: str
    choices: dict[str, Any]


class QuizAnswers(BaseModel):
    stage: str
    results: list[bool]


class BackRequest(BaseModel):
    stage: str


def user_folder(user: models.User) -> Path:
    root = Path(os.environ.get("MLOS_GUIDED_DIR") or Path.home() / ".mlos" / "guided")
    return root / str(user.id)


def project_folder(project_id: str, user: models.User) -> Path:
    folder = user_folder(user) / project_id
    if not re.fullmatch(r"[0-9a-f]{32}", project_id) or not (folder / STATE_FILE).exists():
        raise HTTPException(404, "Project not found.")
    return folder


def bad_request(error: Exception) -> HTTPException:
    return HTTPException(400, str(error))


def view(project_id: str, project: Project) -> dict:
    """Everything the page needs to draw the project."""
    history = {key: {**entry, "outcome": {**entry["outcome"], "quiz": [lessons.coach_quiz(q) for q in entry["outcome"]["quiz"]]}}
               for key, entry in project.state["history"].items()}
    current = project.current_stage()
    try:
        step = project.current_step()
    except ValueError as error:
        raise bad_request(error) from error
    values = project.values
    return {
        "id": project_id,
        "name": project.state.get("name") or project.state["source"],
        "goal": values.get("goal", "predict"),
        "stages": [{"key": s.key, "done": s.key in history} for s in project.stages()],
        "current": current.key if current else None,
        "step": asdict(step) if step else None,
        "history": history,
        "quiz": project.state["quiz"],
        "scores": [{"name": NAMES.get(k, k), "score": v[0], "chosen": k == values.get("model")}
                   for k, v in values.get("scores", {}).items()],
        "metric": values.get("metric"),
        "metrics": values.get("metrics", {}),
        "importance": values.get("importance", []),
        "importance_label": values.get("importance_label", "What the model relies on"),
        "plots": values.get("plots", {}),
    }


def new_project(user: models.User, data_path: Path, source: str, title: str, problem: str) -> dict:
    base = user_folder(user)
    if base.exists() and sum(1 for p in base.iterdir() if p.is_dir()) >= MAX_PROJECTS:
        raise HTTPException(400, f"You can keep up to {MAX_PROJECTS} projects. Delete one first.")
    project_id = uuid.uuid4().hex
    try:
        project = Project.create(base / project_id, data_path)
    except ValueError as error:
        raise bad_request(error) from error
    project.state["name"] = title.strip()[:80] or source[:80]
    project.state["source"] = source[:80]
    project.state["problem"] = problem.strip()[:500]
    project.save()
    return view(project_id, project)


def sample_frame() -> pd.DataFrame:
    """Made-up subscription data, so people can try the flow without a file."""
    rng = np.random.default_rng(7)
    n = 800
    tenure = rng.integers(1, 72, n)
    charges = rng.uniform(25, 130, n).round(2)
    calls = rng.poisson(2, n)
    contract = rng.choice(["Month-to-month", "One year", "Two year"], n, p=[0.55, 0.25, 0.2])
    support = rng.choice(["Yes", "No"], n)
    score = (0.45 * calls - 0.035 * tenure + 0.012 * charges + 1.4 * (contract == "Month-to-month")
             - 0.6 * (support == "Yes") - 1.1 + rng.logistic(0, 0.8, n))
    frame = pd.DataFrame({
        "customer_id": [f"C{1000 + i}" for i in range(n)],
        "tenure_months": tenure,
        "monthly_charges": charges,
        "support_calls": calls,
        "contract": contract,
        "tech_support": support,
        "churn": np.where(score > 0, "Yes", "No"),
    })
    frame.loc[rng.choice(n, 20, replace=False), "monthly_charges"] = np.nan
    return frame


async def read_csv_upload(file: UploadFile) -> bytes:
    if not (file.filename or "").lower().endswith(".csv"):
        raise HTTPException(400, "Please choose a .csv file.")
    content = await file.read(MAX_UPLOAD + 1)
    if len(content) > MAX_UPLOAD:
        raise HTTPException(400, "The file is larger than 5 MB.")
    return content


@router.get("/projects")
def list_projects(user: models.User = Depends(get_current_user)):
    base = user_folder(user)
    found = []
    for folder in sorted(base.glob("*"), key=lambda p: p.stat().st_mtime, reverse=True) if base.exists() else []:
        if (folder / STATE_FILE).exists():
            project = Project(folder)
            found.append({
                "id": folder.name,
                "name": project.state.get("name") or project.state["source"],
                "done": len(project.state["history"]),
                "total": len(project.stages()),
            })
    return found


@router.post("/projects")
async def create_project(file: UploadFile = File(...), title: str = Form(""), problem: str = Form(""),
                         user: models.User = Depends(get_current_user)):
    content = await read_csv_upload(file)
    with tempfile.TemporaryDirectory() as temporary:
        path = Path(temporary) / "data.csv"
        path.write_bytes(content)
        return new_project(user, path, Path(file.filename).name, title, problem)


@router.post("/sample")
def create_sample(title: str = Form(""), problem: str = Form(""),
                  user: models.User = Depends(get_current_user)):
    with tempfile.TemporaryDirectory() as temporary:
        path = Path(temporary) / "data.csv"
        sample_frame().to_csv(path, index=False)
        return new_project(user, path, "Sample: customer churn", title, problem)


@router.get("/projects/{project_id}")
def get_project(project_id: str, user: models.User = Depends(get_current_user)):
    folder = project_folder(project_id, user)
    with _locks[project_id]:
        return view(project_id, Project(folder))


@router.post("/projects/{project_id}/submit")
def submit(project_id: str, body: Choices, user: models.User = Depends(get_current_user)):
    folder = project_folder(project_id, user)
    with _locks[project_id]:
        project = Project(folder)
        current = project.current_stage()
        if current is None or current.key != body.stage:
            raise HTTPException(409, "This stage was already submitted. Reload the page.")
        try:
            project.submit(body.choices)
        except ValueError as error:
            raise bad_request(error) from error
        return view(project_id, project)


@router.post("/projects/{project_id}/quiz", status_code=204)
def record_quiz(project_id: str, body: QuizAnswers, user: models.User = Depends(get_current_user)):
    folder = project_folder(project_id, user)
    with _locks[project_id]:
        project = Project(folder)
        if body.stage not in project.state["history"]:
            raise HTTPException(400, "That stage is not finished.")
        project.record_quiz(body.stage, body.results[:10])
    return Response(status_code=204)


@router.post("/projects/{project_id}/back")
def go_back(project_id: str, body: BackRequest, user: models.User = Depends(get_current_user)):
    folder = project_folder(project_id, user)
    with _locks[project_id]:
        project = Project(folder)
        try:
            project.go_back(body.stage)
        except ValueError as error:
            raise bad_request(error) from error
        return view(project_id, project)


@router.get("/projects/{project_id}/download/{name}")
def download(project_id: str, name: str, user: models.User = Depends(get_current_user)):
    folder = project_folder(project_id, user)
    path = folder / "export" / name
    if name in DOCUMENTS and not path.is_file():
        # Projects finished before the documents became Word files get them on first download.
        with _locks[project_id]:
            project = Project(folder)
            if project.current_stage() is None:
                report.write_documents(project, list(project.state["history"].values()))
    if name not in DOWNLOADS or not path.is_file():
        raise HTTPException(404, "File not found.")
    return FileResponse(path, filename=name)


@router.post("/projects/{project_id}/predict")
async def predict(project_id: str, file: UploadFile = File(...), user: models.User = Depends(get_current_user)):
    folder = project_folder(project_id, user)
    content = await read_csv_upload(file)
    try:
        result = report.predict(Project(folder), io.BytesIO(content))
    except ValueError as error:
        raise bad_request(error) from error
    return Response(result.to_csv(index=False), media_type="text/csv")


@router.delete("/projects/{project_id}", status_code=204)
def delete_project(project_id: str, user: models.User = Depends(get_current_user)):
    folder = project_folder(project_id, user)
    with _locks[project_id]:
        shutil.rmtree(folder)
    return Response(status_code=204)
