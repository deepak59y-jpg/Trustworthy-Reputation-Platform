from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.main import app, INTERNAL_API_KEY, ENDORSEMENT_RATE_LIMIT_MAX, _endorsement_request_log

client = TestClient(app)


def _internal_headers(user_id) -> dict:
    return {"X-Internal-Key": INTERNAL_API_KEY, "X-User-Id": str(user_id)}


@pytest.fixture(autouse=True)
def _reset_rate_limit():
    _endorsement_request_log.clear()
    yield
    _endorsement_request_log.clear()


def _register(username: str) -> str:
    res = client.post("/api/v1/auth/register", json={"username": username, "password": "correct-horse-battery"})
    assert res.status_code == 201, res.text
    return res.json()["id"]


def test_register_and_login_round_trip():
    username = f"pytest_user_{uuid4().hex[:8]}"
    user_id = _register(username)

    login_res = client.post("/api/v1/auth/login", json={"username": username, "password": "correct-horse-battery"})
    assert login_res.status_code == 200
    assert login_res.json()["id"] == user_id


def test_login_rejects_wrong_password():
    username = f"pytest_user_{uuid4().hex[:8]}"
    _register(username)

    res = client.post("/api/v1/auth/login", json={"username": username, "password": "totally-wrong"})
    assert res.status_code == 401


def test_register_rejects_duplicate_username():
    username = f"pytest_user_{uuid4().hex[:8]}"
    _register(username)

    res = client.post("/api/v1/auth/register", json={"username": username, "password": "another-password"})
    assert res.status_code == 409


def test_self_endorsement_rejected_at_api_layer():
    user_id = str(uuid4())
    res = client.post("/api/v1/endorsements", json={
        "source_user_id": user_id,
        "target_user_id": user_id,
        "stake_weight": 0.5,
    })
    assert res.status_code == 422


def test_endorsement_rate_limit():
    source_id = str(uuid4())
    for _ in range(ENDORSEMENT_RATE_LIMIT_MAX):
        res = client.post("/api/v1/endorsements", json={
            "source_user_id": source_id,
            "target_user_id": str(uuid4()),
            "stake_weight": 0.5,
        })
        assert res.status_code == 201

    over_limit_res = client.post("/api/v1/endorsements", json={
        "source_user_id": source_id,
        "target_user_id": str(uuid4()),
        "stake_weight": 0.5,
    })
    assert over_limit_res.status_code == 429


def _create_milestone(client_id: str, provider_id: str, deadline: datetime, actor_id: str) -> dict:
    res = client.post(
        "/api/v1/milestones",
        json={
            "client_id": client_id,
            "provider_id": provider_id,
            "title": "Ship the milestone tracking API",
            "deadline": deadline.isoformat(),
        },
        headers=_internal_headers(actor_id),
    )
    assert res.status_code == 201, res.text
    return res.json()


def test_milestone_requires_internal_auth():
    client_id, provider_id = str(uuid4()), str(uuid4())
    deadline = datetime.now(timezone.utc) + timedelta(days=1)
    res = client.post(
        "/api/v1/milestones",
        json={"client_id": client_id, "provider_id": provider_id, "title": "No headers here", "deadline": deadline.isoformat()},
    )
    assert res.status_code in (401, 422)  # missing required headers


def test_milestone_creation_requires_actor_to_be_a_party():
    client_id, provider_id, outsider_id = str(uuid4()), str(uuid4()), str(uuid4())
    deadline = datetime.now(timezone.utc) + timedelta(days=1)
    res = client.post(
        "/api/v1/milestones",
        json={"client_id": client_id, "provider_id": provider_id, "title": "Should be rejected", "deadline": deadline.isoformat()},
        headers=_internal_headers(outsider_id),
    )
    assert res.status_code == 403


def test_milestone_full_state_machine_on_time_delivery():
    client_id, provider_id = str(uuid4()), str(uuid4())
    deadline = datetime.now(timezone.utc) + timedelta(days=1)

    milestone = _create_milestone(client_id, provider_id, deadline, actor_id=client_id)
    assert milestone["status"] == "Proposed"
    milestone_id = milestone["id"]

    # Only the provider may accept (Proposed -> Active)
    forbidden = client.patch(
        f"/api/v1/milestones/{milestone_id}/status", json={"new_status": "Active"}, headers=_internal_headers(client_id)
    )
    assert forbidden.status_code == 403

    accept = client.patch(
        f"/api/v1/milestones/{milestone_id}/status", json={"new_status": "Active"}, headers=_internal_headers(provider_id)
    )
    assert accept.status_code == 200
    assert accept.json()["status"] == "Active"

    deliver = client.patch(
        f"/api/v1/milestones/{milestone_id}/status", json={"new_status": "Delivered"}, headers=_internal_headers(provider_id)
    )
    assert deliver.status_code == 200
    body = deliver.json()
    assert body["status"] == "Delivered"
    assert body["on_time"] is True
    assert body["submitted_at"] is not None

    # Delivered -> Active is not a valid transition
    invalid = client.patch(
        f"/api/v1/milestones/{milestone_id}/status", json={"new_status": "Active"}, headers=_internal_headers(provider_id)
    )
    assert invalid.status_code == 409


def test_milestone_late_delivery_marked_not_on_time():
    client_id, provider_id = str(uuid4()), str(uuid4())
    deadline = datetime.now(timezone.utc) - timedelta(seconds=5)  # already overdue

    milestone = _create_milestone(client_id, provider_id, deadline, actor_id=provider_id)
    milestone_id = milestone["id"]

    client.patch(f"/api/v1/milestones/{milestone_id}/status", json={"new_status": "Active"}, headers=_internal_headers(provider_id))
    deliver = client.patch(
        f"/api/v1/milestones/{milestone_id}/status", json={"new_status": "Delivered"}, headers=_internal_headers(provider_id)
    )
    assert deliver.status_code == 200
    assert deliver.json()["on_time"] is False


def test_only_client_may_dispute():
    client_id, provider_id = str(uuid4()), str(uuid4())
    deadline = datetime.now(timezone.utc) + timedelta(days=1)

    milestone = _create_milestone(client_id, provider_id, deadline, actor_id=client_id)
    milestone_id = milestone["id"]
    client.patch(f"/api/v1/milestones/{milestone_id}/status", json={"new_status": "Active"}, headers=_internal_headers(provider_id))

    provider_dispute = client.patch(
        f"/api/v1/milestones/{milestone_id}/status", json={"new_status": "Disputed"}, headers=_internal_headers(provider_id)
    )
    assert provider_dispute.status_code == 403

    client_dispute = client.patch(
        f"/api/v1/milestones/{milestone_id}/status", json={"new_status": "Disputed"}, headers=_internal_headers(client_id)
    )
    assert client_dispute.status_code == 200
    assert client_dispute.json()["status"] == "Disputed"


def test_milestone_appears_in_both_parties_history():
    client_id, provider_id = str(uuid4()), str(uuid4())
    deadline = datetime.now(timezone.utc) + timedelta(days=2)
    milestone = _create_milestone(client_id, provider_id, deadline, actor_id=client_id)

    client_history = client.get(f"/api/v1/users/{client_id}/milestones").json()
    provider_history = client.get(f"/api/v1/users/{provider_id}/milestones").json()

    assert any(m["id"] == milestone["id"] and m["role"] == "Client" for m in client_history)
    assert any(m["id"] == milestone["id"] and m["role"] == "Provider" for m in provider_history)


def test_reputation_reflects_on_time_delivery():
    client_id, provider_id = str(uuid4()), str(uuid4())
    deadline = datetime.now(timezone.utc) + timedelta(days=1)

    before = client.get(f"/api/v1/reputation/{provider_id}").json()
    assert before["metrics"]["delivery_velocity"] == 0.0

    milestone = _create_milestone(client_id, provider_id, deadline, actor_id=provider_id)
    client.patch(f"/api/v1/milestones/{milestone['id']}/status", json={"new_status": "Active"}, headers=_internal_headers(provider_id))
    client.patch(f"/api/v1/milestones/{milestone['id']}/status", json={"new_status": "Delivered"}, headers=_internal_headers(provider_id))

    after = client.get(f"/api/v1/reputation/{provider_id}").json()
    assert after["metrics"]["delivery_velocity"] == 1.0
    assert after["metrics"]["composite_score"] > before["metrics"]["composite_score"]
