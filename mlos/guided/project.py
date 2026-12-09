"""
Project state for a guided project.

Everything lives inside one project folder (no globals, no shared files), so many
users and projects can run side by side. The terminal, and later the web app,
drive the same two calls: `current_step()` and `submit()`.
"""

import json
import shutil
from dataclasses import asdict, dataclass, field
from pathlib import Path

import pandas as pd

from mlos.guided import lessons

STATE_FILE = "project.json"


@dataclass
class Option:
    value: str
    label: str
    hint: str = ""  # what this choice means in real life, shown when it is selected


@dataclass
class Decision:
    """Something the learner decides, with a recommendation and the reason for it."""

    key: str
    prompt: str
    why: str
    options: list[Option]
    recommended: object  # a value, or a list of values when multiple is True
    multiple: bool = False


@dataclass
class Quiz:
    """A check-your-understanding question. It doubles as interview practice."""

    question: str
    options: list[str]
    answer: int
    explanation: str


@dataclass
class Step:
    """What one stage shows before the learner decides."""

    key: str
    title: str
    goal: str
    findings: list[str]
    decisions: list[Decision]
    learn: str
    lesson: list = field(default_factory=list)  # short teaching slides, see lessons.py
    guess: dict | None = None  # a question answered before the real number is shown
    demo: dict | None = None  # data for a live demo on this stage
    story: dict | None = None  # a real-world case that went wrong in this way
    teaching: int = 0  # which version of the teaching content this step was saved with


@dataclass
class Outcome:
    """What happened after the decisions: what was done, why, and what to remember."""

    done: list[str]
    quiz: list[Quiz] = field(default_factory=list)
    interview: list[tuple[str, str]] = field(default_factory=list)


class Project:
    def __init__(self, folder: str | Path):
        self.folder = Path(folder)
        path = self.folder / STATE_FILE
        if not path.exists():
            raise FileNotFoundError(f"No guided project in {self.folder}")
        self.state = json.loads(path.read_text(encoding="utf-8"))
        self._data = None

    @classmethod
    def create(cls, folder: str | Path, data_path: str | Path) -> "Project":
        folder, data_path = Path(folder), Path(data_path)
        if (folder / STATE_FILE).exists():
            raise FileExistsError(f"{folder} already holds a project")
        frame = pd.read_csv(data_path)
        if len(frame) < 30 or len(frame.columns) < 2:
            raise ValueError("Need at least 30 rows and 2 columns.")
        folder.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(data_path, folder / "data.csv")  # the project keeps its own copy
        state = {"source": data_path.name, "values": {}, "history": {}, "quiz": {}, "test_looks": 0}
        (folder / STATE_FILE).write_text(json.dumps(state, indent=2), encoding="utf-8")
        return cls(folder)

    def save(self) -> None:
        temporary = self.folder / (STATE_FILE + ".tmp")
        temporary.write_text(json.dumps(self.state, indent=2), encoding="utf-8")
        temporary.replace(self.folder / STATE_FILE)

    @property
    def data(self) -> pd.DataFrame:
        if self._data is None:
            self._data = pd.read_csv(self.folder / "data.csv")
        return self._data

    @property
    def values(self) -> dict:
        """Decisions and results that later stages build on."""
        return self.state["values"]

    def stages(self):
        """The stages of this project. Stage 1 chooses the goal, and the goal decides the rest."""
        from mlos.guided.flows import stages_for

        return stages_for(self)

    def current_stage(self):
        return next((s for s in self.stages() if s.key not in self.state["history"]), None)

    def current_step(self) -> Step | None:
        stage = self.current_stage()
        if stage is None:
            return None
        # Some steps train models, so each is computed once and kept with the project.
        saved = self.state.get("step")
        if saved is None or saved["key"] != stage.key:
            saved = self.state["step"] = asdict(stage.step(self))
            self.save()
        if saved.get("teaching") != lessons.VERSION:  # new, or saved before the current lessons
            saved.update(lesson=lessons.lesson(stage.key, self), guess=lessons.guess(stage.key, self),
                         demo=lessons.demo(stage.key, self), story=lessons.story(stage.key, self), teaching=lessons.VERSION)
            self.save()
        decisions = [
            Decision(**{**d, "options": [Option(**{**o, "hint": lessons.hint(d["key"], o["value"])}) for o in d["options"]]})
            for d in saved["decisions"]
        ]
        return Step(**{**saved, "decisions": decisions})

    def submit(self, choices: dict | None = None) -> Outcome:
        """Apply decisions to the current stage. Missing choices use the recommendation."""
        stage = self.current_stage()
        if stage is None:
            raise ValueError("The project is already complete.")
        step = self.current_step()
        choices = dict(choices or {})
        unknown = set(choices) - {d.key for d in step.decisions}
        if unknown:
            raise ValueError(f"Unknown decisions: {sorted(unknown)}")
        for decision in step.decisions:
            chosen = choices.setdefault(decision.key, decision.recommended)
            allowed = {o.value for o in decision.options}
            picked = chosen if decision.multiple else [chosen]
            if not isinstance(picked, list) or not set(picked) <= allowed:
                raise ValueError(f"Invalid choice for '{decision.key}': {chosen!r}")
        outcome = stage.apply(self, choices)
        self.state.pop("step", None)

        def label(decision):
            names = {o.value: o.label for o in decision.options}
            chosen = choices[decision.key]
            return [names[v] for v in chosen] if decision.multiple else names[chosen]

        self.state["history"][stage.key] = {
            "title": step.title,
            "findings": step.findings,
            "decisions": [
                {"prompt": d.prompt, "why": d.why, "chosen": choices[d.key], "recommended": d.recommended,
                 "label": label(d)}
                for d in step.decisions if d.key in choices
            ],
            "outcome": asdict(outcome),
        }
        self.save()
        return outcome

    def go_back(self, stage_key: str) -> None:
        """Redo a stage and everything after it."""
        keys = [s.key for s in self.stages()]
        if stage_key not in keys:
            raise ValueError(f"Unknown stage '{stage_key}'. Stages: {', '.join(keys)}")
        for key in keys[keys.index(stage_key):]:
            self.state["history"].pop(key, None)
            self.state["quiz"].pop(key, None)
        self.state.pop("step", None)
        if keys.index(stage_key) <= keys.index("evaluate"):
            # The old model no longer matches the decisions.
            (self.folder / "export" / "model.joblib").unlink(missing_ok=True)
        self.save()

    def record_quiz(self, stage_key: str, results: list[bool]) -> None:
        self.state["quiz"][stage_key] = results
        self.save()
