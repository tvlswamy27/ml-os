import pytest

from mlos.guided import lessons
from mlos.guided.project import Project
from mlos.guided.stages import STAGES
from tests.test_guided import make_data


def test_every_stage_teaches_with_the_learners_own_words(tmp_path):
    project = Project.create(tmp_path / "p", make_data(tmp_path, "binary"))
    project.state["problem"] = "Find customers who will leave"
    shown = []
    while (stage := project.current_stage()) is not None:
        step = project.current_step()
        assert len(step.lesson) >= 2, stage.key
        for slide in step.lesson:
            assert slide["title"] and slide["text"] and slide["example"], (stage.key, slide["title"])
            assert all(term in lessons.TERMS for term, _ in slide["terms"])
        shown.append(step)
        project.submit()
    assert "Find customers who will leave" in shown[0].lesson[0]["text"]
    assert f"{len(project.data):,} rows" in shown[3].lesson[0]["text"]
    # Every choice the learner can make explains itself.
    for step in shown:
        for decision in step.decisions:
            for option in decision.options:
                assert option.hint, (decision.key, option.value)


def test_guess_uses_the_real_share(tmp_path):
    project = Project.create(tmp_path / "p", make_data(tmp_path, "binary"))
    project.submit()  # problem: the target is the last column
    step = project.current_step()
    rare = lessons.rare_share(project)
    assert step.guess["answer"] == rare[1] and str(rare[1]) in step.guess["reveal"]
    assert any(str(rare[3]) in slide["text"] for slide in step.lesson)


def test_no_guess_without_two_outcomes(tmp_path):
    project = Project.create(tmp_path / "p", make_data(tmp_path, "regression"))
    project.submit()
    assert project.current_step().guess is None


def test_old_saved_step_gets_a_lesson(tmp_path):
    project = Project.create(tmp_path / "p", make_data(tmp_path, "binary"))
    project.current_step()
    project.state["step"].pop("lesson")
    project.state["step"].pop("guess")
    assert Project(tmp_path / "p").current_step().lesson


@pytest.mark.parametrize("kind", ["binary", "multiclass", "regression"])
def test_second_layer_for_every_stage_and_quiz(tmp_path, kind):
    project = Project.create(tmp_path / "p", make_data(tmp_path, kind))
    seen_demos = {}
    while (stage := project.current_stage()) is not None:
        step = project.current_step()
        assert step.story and step.story["lesson"] and step.story["source"], stage.key
        assert all(slide["simple"] for slide in step.lesson), (stage.key, [s["title"] for s in step.lesson if not s["simple"]])
        if step.demo:
            seen_demos[stage.key] = step.demo
        project.submit()
    assert seen_demos["split"]["kind"] == "folds" and seen_demos["split"]["rows"] > 0
    if kind == "binary":
        demo = seen_demos["evaluate"]
        assert demo["kind"] == "threshold" and len(demo["points"]) > 10
        for point in demo["points"]:  # the four counts always cover every row, and positives never change
            assert point["tp"] + point["fp"] + point["fn"] + point["tn"] == demo["total"]
            assert point["tp"] + point["fn"] == demo["positives"]
        flagged = [p["tp"] + p["fp"] for p in demo["points"]]
        assert flagged == sorted(flagged, reverse=True)  # a higher cut-off never flags more
    else:
        assert "evaluate" not in seen_demos

    for entry in project.state["history"].values():
        for quiz in entry["outcome"]["quiz"]:
            coached = lessons.coach_quiz(quiz)
            assert len(coached["traps"]) == len(quiz["options"]), quiz["question"]
            assert coached["traps"][quiz["answer"]] == ""
            assert all(coached["traps"][i] for i in range(len(quiz["options"])) if i != quiz["answer"])
            again = coached["again"]
            assert 0 <= again["answer"] < len(again["options"]) and again["explanation"]


def test_api_sends_coaching_and_demo(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient

    from mlos.ui.api.main import app
    from mlos.ui.api.routers.auth import get_current_user

    monkeypatch.setenv("MLOS_GUIDED_DIR", str(tmp_path / "store"))
    app.dependency_overrides[get_current_user] = lambda: type("User", (), {"id": 7})()
    try:
        client = TestClient(app)
        view = client.post("/api/guided/sample", data={"title": "T", "problem": "P"}).json()
        base = f"/api/guided/projects/{view['id']}"
        while view["current"]:
            if view["current"] == "split":
                assert view["step"]["demo"]["kind"] == "folds"
            if view["current"] == "evaluate":
                assert view["step"]["demo"]["kind"] == "threshold"
            view = client.post(f"{base}/submit", json={"stage": view["current"], "choices": {}}).json()
        quizzes = [q for entry in view["history"].values() for q in entry["outcome"]["quiz"]]
        assert quizzes and all("traps" in q and "again" in q for q in quizzes)
    finally:
        app.dependency_overrides.pop(get_current_user, None)
