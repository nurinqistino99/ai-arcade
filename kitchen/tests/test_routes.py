import os

import pytest
from fastapi.testclient import TestClient

import jobs
import main

GATEWAY = {"x-internal-secret": os.environ["INTERNAL_SECRET"], "x-player-id": "AR-ONE"}
ORDER = {"ingredients": ["rice", "carrot", "onion"], "allergies": ["shellfish"], "servings": 2}


@pytest.fixture
def client(kitchen):
    with TestClient(main.app) as c:
        yield c


def test_a_call_without_the_internal_secret_is_refused(client):
    assert client.post("/orders", json=ORDER).status_code == 403
    assert client.post("/orders", json=ORDER, headers={**GATEWAY, "x-internal-secret": "wrong"}).status_code == 403


def test_health_needs_no_secret(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_the_allergen_list_comes_from_the_code(client):
    assert set(client.get("/allergens", headers=GATEWAY).json()["allergens"]) == {"peanut", "dairy", "egg", "shellfish"}


def test_an_order_is_accepted_then_served(client):
    started = client.post("/orders", json=ORDER, headers=GATEWAY)
    assert started.status_code == 202
    order_id = started.json()["id"]
    jobs.wait(order_id)
    done = client.get(f"/orders/{order_id}", headers=GATEWAY).json()
    assert done["status"] == "served"
    assert done["dish"]["score"] >= 7


def test_errors_use_the_one_error_shape(client):
    bad = client.post("/orders", json={**ORDER, "allergies": ["kryptonite"]}, headers=GATEWAY)
    assert bad.status_code == 400 and set(bad.json()) == {"code", "message"}
    missing = client.get("/orders/nope", headers=GATEWAY)
    assert missing.status_code == 404 and set(missing.json()) == {"code", "message"}
    wrong_type = client.post("/orders", json={"ingredients": "x" * 5000}, headers=GATEWAY)
    assert wrong_type.status_code in (400, 422) and set(wrong_type.json()) == {"code", "message"}
