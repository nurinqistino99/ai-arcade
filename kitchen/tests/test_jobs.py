import threading

import pytest

import crew
import jobs

ORDER = {"ingredients": ["rice", "carrot", "onion"], "allergies": [], "servings": 2}


def test_a_job_runs_and_serves(kitchen):
    job = jobs.start("AR-ONE", ORDER)
    jobs.wait(job["id"])
    view = jobs.view(job["id"], "AR-ONE")
    assert view["status"] == "served"
    assert view["dish"]["recipe"]["title"] == "Golden Rice Bowl"
    assert view["progress"]


@pytest.fixture
def slow_kitchen(kitchen, monkeypatch):
    gate = threading.Event()
    original = crew.cook

    def slow(*args):
        gate.wait(10)
        return original(*args)

    monkeypatch.setattr(crew, "cook", slow)
    yield gate
    gate.set()


def test_a_second_job_for_the_same_player_is_refused_while_the_first_runs(slow_kitchen):
    first = jobs.start("AR-ONE", ORDER)
    with pytest.raises(jobs.JobError) as refused:
        jobs.start("AR-ONE", ORDER)
    assert refused.value.status == 409
    assert jobs.start("AR-TWO", ORDER)["status"] == "running", "other players are not blocked"
    slow_kitchen.set()
    jobs.wait(first["id"])
    assert jobs.start("AR-ONE", ORDER)["status"] in ("running", "served"), "allowed again after it ends"


def test_progress_can_be_read_while_cooking(slow_kitchen):
    job = jobs.start("AR-ONE", ORDER)
    view = jobs.view(job["id"], "AR-ONE")
    assert view["status"] == "running"
    slow_kitchen.set()


def test_a_failed_model_step_marks_the_job_failed_and_serves_nothing(kitchen, monkeypatch):
    monkeypatch.setattr(crew, "cook", lambda *a: (_ for _ in ()).throw(TimeoutError("slow model")))
    job = jobs.start("AR-ONE", ORDER)
    jobs.wait(job["id"])
    view = jobs.view(job["id"], "AR-ONE")
    assert view["status"] == "failed"
    assert view["dish"] is None
    assert "slow model" not in str(view), "no internal error text reaches the page"


def test_a_job_that_takes_too_long_is_failed(slow_kitchen, monkeypatch):
    monkeypatch.setattr(jobs, "MAX_JOB_SECONDS", 0)
    job = jobs.start("AR-ONE", ORDER)
    view = jobs.view(job["id"], "AR-ONE")
    assert view["status"] == "failed" and view["dish"] is None
    monkeypatch.setattr(jobs, "MAX_JOB_SECONDS", 180)
    assert jobs.start("AR-ONE", ORDER)["status"] == "running", "a stuck job does not block the player forever"


def test_a_bad_order_is_refused_before_a_job_starts(kitchen):
    with pytest.raises(jobs.JobError):
        jobs.start("AR-ONE", {**ORDER, "allergies": ["kryptonite"]})
    with pytest.raises(jobs.JobError):
        jobs.start("AR-ONE", {**ORDER, "servings": 50})


def test_a_list_typed_as_one_line_is_split_into_items():
    # Found by the eval harness (kitchen-edge-08): "rice, egg, carrot" used to stay one item and be refused.
    order = jobs.check_order({**ORDER, "ingredients": "rice, egg\ncarrot"})
    assert order["ingredients"] == ["rice", "egg", "carrot"]


def test_another_player_cannot_see_my_job(kitchen):
    job = jobs.start("AR-ONE", ORDER)
    with pytest.raises(jobs.JobError) as refused:
        jobs.view(job["id"], "AR-TWO")
    assert refused.value.status == 404


def test_a_refused_dish_shows_the_best_attempt_without_serving_it(monkeypatch):
    from conftest import Kitchen
    fake = Kitchen(scores=(3, 5, 4))
    monkeypatch.setattr(crew, "inspect_pantry", fake.inspect)
    monkeypatch.setattr(crew, "cook", lambda *a: fake.cook(*a))
    monkeypatch.setattr(crew, "judge", fake.judge)
    job = jobs.start("AR-ONE", ORDER)
    jobs.wait(job["id"])
    view = jobs.view(job["id"], "AR-ONE")
    assert view["status"] == "refused" and view["dish"] is None
    assert view["best"]["score"] == 5
    assert view["message"].startswith("Not served this time")


def test_a_served_dish_reports_the_critic_score_and_redos(monkeypatch):
    from conftest import Kitchen
    fake = Kitchen(scores=(5, 8))
    monkeypatch.setattr(crew, "inspect_pantry", fake.inspect)
    monkeypatch.setattr(crew, "cook", lambda *a: fake.cook(*a))
    monkeypatch.setattr(crew, "judge", fake.judge)
    job = jobs.start("AR-ONE", ORDER)
    assert job["report"] is None, "no report while cooking"
    jobs.wait(job["id"])
    view = jobs.view(job["id"], "AR-ONE")
    assert view["report"] == {"game_ref": job["id"], "outcome": "served", "points": 8, "effort": 1}


def test_a_refused_dish_reports_no_points(monkeypatch):
    from conftest import Kitchen
    fake = Kitchen(scores=(3, 5, 4))
    monkeypatch.setattr(crew, "inspect_pantry", fake.inspect)
    monkeypatch.setattr(crew, "cook", lambda *a: fake.cook(*a))
    monkeypatch.setattr(crew, "judge", fake.judge)
    job = jobs.start("AR-ONE", ORDER)
    jobs.wait(job["id"])
    assert jobs.view(job["id"], "AR-ONE")["report"] == {"game_ref": job["id"], "outcome": "refused", "points": 0,
                                                         "effort": 2}


def test_a_failed_job_reports_nothing(kitchen, monkeypatch):
    monkeypatch.setattr(crew, "cook", lambda *a: (_ for _ in ()).throw(TimeoutError("slow")))
    job = jobs.start("AR-ONE", ORDER)
    jobs.wait(job["id"])
    assert jobs.view(job["id"], "AR-ONE")["report"] is None, "a kitchen problem is not the player's loss"
