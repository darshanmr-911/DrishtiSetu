from io import BytesIO
from uuid import uuid4
import secrets
import os

import pytest
from alembic import command
from alembic.config import Config
from argon2 import PasswordHasher
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import select

from app.config import settings
from app.main import app
from app.registry import engine, accounts, patients, events


@pytest.fixture
def registry(tmp_path, monkeypatch):
    engine.cache_clear()
    url = f"sqlite:///{tmp_path}/test.db"
    if os.getenv("TEST_TEMP_POSTGRES") == "1":
        import pgserver
        from tempfile import mkdtemp

        server = pgserver.get_server(mkdtemp(dir="/tmp"), cleanup_mode="delete")
        url = server.get_uri().replace("postgresql://", "postgresql+psycopg://")
    monkeypatch.setattr(settings, "database_url", url)
    monkeypatch.setattr(settings, "record_key", Fernet.generate_key().decode())
    monkeypatch.setattr(settings, "jwt_secret", secrets.token_hex(32))
    monkeypatch.setattr(settings, "model_version", "fixture")
    command.upgrade(Config("alembic.ini"), "head")
    command.check(Config("alembic.ini"))
    client = TestClient(app)
    password = secrets.token_urlsafe()
    hashed = PasswordHasher().hash(password)

    def session(name, role="worker", facility="A"):
        with engine().begin() as db:
            db.execute(
                accounts.insert().values(
                    username=name, role=role, facility=facility, password_hash=hashed
                )
            )
        res = client.post(
            "/api/v1/login", json={"username": name, "password": password}
        )
        return {"Authorization": "Bearer " + res.json()["access_token"]}

    yield client, session
    engine().dispose()
    if os.getenv("TEST_TEMP_POSTGRES") == "1":
        server.cleanup()
    engine.cache_clear()


def register(client, headers):
    data = {"alias": "synthetic-only", "id": str(uuid4()), "consent": True}
    url = "/api/v1/patients"
    assert client.post(url, json=data, headers=headers).is_success
    return url + "/" + data["id"], data


def test_isolation(registry):
    client, session = registry
    worker = session("worker")
    url, data = register(client, worker)
    assert client.get(url).status_code == 401
    assert client.get(url, headers=session("other", facility="B")).status_code == 404
    assert client.get(url, headers=session("district", "district")).status_code == 403
    assert client.get(url, headers=worker).json()["patient"] == data
    for fields, code in [
        ({}, 200),
        ({"alias": "changed"}, 409),
        ({"consent": False}, 422),
    ]:
        assert (
            client.post(
                "/api/v1/patients", json={**data, **fields}, headers=worker
            ).status_code
            == code
        )
    with engine().connect() as db:
        assert b"synthetic-only" not in db.scalar(select(patients.c.details))
        assert list(db.scalars(select(events.c.action))).count("REGISTER") == 1


def upload(client, worker, url):
    files = {}
    for name, color in [("left", 0), ("right", 255)]:
        buf = BytesIO()
        Image.new("L", (512, 512), color).save(buf, "PNG")
        files[name] = (name + ".png", buf.getvalue())
    key = str(uuid4())
    exam = url + "/exams/" + key
    for _ in range(2):
        assert client.put(exam, files=files, headers=worker).json()["retake"] == [
            "LEFT",
            "RIGHT",
        ]
    assert len(client.get(url, headers=worker).json()["exams"]) == 1
    image = client.get(f"/api/v1/exams/{key}/images/LEFT", headers=worker)
    assert image.content == files["left"][1]
    assert (
        client.put(
            exam, files={**files, "right": files["left"]}, headers=worker
        ).status_code
        == 409
    )
    return key


def test_exam(registry):
    client, session = registry
    worker = session("worker")
    url, _ = register(client, worker)
    upload(client, worker, url)


def test_referral(registry, tmp_path, monkeypatch):
    import json

    client, session = registry
    worker, doctor = session("worker"), session("doctor", "ophthalmologist")
    url, _ = register(client, worker)
    key = upload(client, worker, url)
    endpoint = f"/api/v1/exams/{key}/decision"
    data = {"action": "REFER", "notes": "fixture", "hospital_id": "test"}
    monkeypatch.setattr(settings, "hospital_directory", "")
    assert client.post(endpoint, headers=worker, json=data).status_code == 403
    assert client.post(endpoint, headers=doctor, json=data).status_code == 422
    path = tmp_path / "directory.json"
    path.write_text(
        json.dumps(
            [
                dict(
                    id="test",
                    name="fixture",
                    phone="000000",
                    hours="fixture",
                    latitude=0,
                    longitude=0,
                    ophthalmology=True,
                    urgent_eye_care=False,
                    schemes=[],
                    source="https://example.org",
                    verified_on="2020-01-01",
                    valid_until="2099-01-01",
                )
            ]
        )
    )
    monkeypatch.setattr(settings, "hospital_directory", str(path))
    search = "/api/v1/hospitals/search"
    assert (
        client.post(search + "?urgent=true", headers=worker, json=[0, 0]).json()[
            "matches"
        ]
        == []
    )
    assert (
        client.post(search, headers=worker, json=[0, 0]).json()["matches"][0][
            "distance_km"
        ]
        == 0
    )
    assert client.post(endpoint, headers=doctor, json=data).is_success
    assert client.post(endpoint, headers=doctor, json=data).status_code == 409
    assert client.post(
        endpoint, headers=doctor, json={"action": "VISITED", "notes": "fixture"}
    ).is_success


def test_web_workspace(registry):
    client, session = registry
    worker, district, admin = (
        session("worker"),
        session("district", "district"),
        session("admin", "admin"),
    )
    url, data = register(client, worker)
    key = upload(client, worker, url)
    assert client.get("/api/v1/patients", headers=worker).json() == [data]
    assert client.get("/api/v1/queue", headers=worker).json()[0]["id"] == key
    assert client.get("/api/v1/queue", headers=admin).status_code == 403
    assert client.get("/api/v1/admin", headers=admin).json()["events"] > 0
    assert client.get("/api/v1/analytics", headers=district).json() == {}
    assert client.get(
        "/api/v1/analytics?export=xlsx", headers=district
    ).content.startswith(b"PK")
    report_url = f"/api/v1/exams/{key}/report.pdf"
    result = client.get(report_url, headers=worker)
    assert result.content.startswith(b"%PDF")
    assert result.content.count(b"/Subtype /Image") == 2
    assert result.headers["Cache-Control"] == "no-store"
    assert client.get(report_url, headers=district).status_code == 403
    other = session("outside", facility="B")
    assert client.get(report_url, headers=other).status_code == 404


def test_manual_review_when_disabled(registry, monkeypatch, camera_field):
    client, session = registry
    monkeypatch.setattr(settings, "matlab_mode", "disabled")
    monkeypatch.setattr(settings, "model_version", "")
    user = session("worker")
    url, _ = register(client, user)
    files = {}
    for side in ("left", "right"):
        files[side] = (side + ".png", camera_field(5 if side == "right" else 0))
    result = client.put(
        url + "/exams/" + str(uuid4()), files=files, headers=user
    ).json()
    assert all(
        e["status"] == "MANUAL_REVIEW" and e["aiResult"] is None for e in result["eyes"]
    )


def test_token_expiry_and_redaction(registry):
    import jwt

    client, session = registry
    headers = session("worker")
    response = client.get("/api/v1/patients", headers=headers)
    assert response.headers["cache-control"] == "no-store"
    token = headers["Authorization"].split()[1]
    claims = jwt.decode(
        token, settings.jwt_secret, algorithms=["HS256"], audience="drishtisetu"
    )
    claims["exp"] = 1
    expired = jwt.encode(claims, settings.jwt_secret, algorithm="HS256")
    assert (
        client.get(
            "/api/v1/patients", headers={"Authorization": "Bearer " + expired}
        ).status_code
        == 401
    )
    invalid = client.post("/api/v1/login", json={"password": "private-test-input"})
    assert invalid.status_code == 422 and "private-test-input" not in invalid.text


def test_partial_failure_retry_and_pdf(registry, monkeypatch, camera_field):
    """Replay a test contract only. No weights or patient records involved."""
    from app.services import engine as model
    from app.schemas import ScreeningResponse
    from app.registry import exams
    from app.routes.registry import unseal
    from sqlalchemy import select
    from test_explanation import valid_payload

    client, session = registry
    headers = session("worker")
    url, _ = register(client, headers)
    key = str(uuid4())
    path = f"/api/v1/exams/{key}"
    left, right = camera_field(), camera_field(5)
    calls = []

    def transport(content, *_):
        with engine().connect() as db:
            saved = unseal(db.scalar(select(exams.c.report)))
            assert saved["inference_status"] == "PROCESSING"
        calls.append(content)
        if len(calls) == 2:
            raise RuntimeError("private diagnostic")
        return ScreeningResponse.model_validate({**valid_payload, "explainability": None})

    monkeypatch.setattr(model, "version", "contract-only")
    monkeypatch.setattr(model, "infer", transport)
    failed = client.put(url + "/exams/" + key, headers=headers,
                        files={"left": ("l.png", left), "right": ("r.png", right)}).json()
    assert failed["inference_status"] == "FAILED"
    assert failed["eyes"][1]["aiResult"] is None
    assert "private diagnostic" not in str(failed)
    assert client.post(path + "/retry", headers=session("outside", facility="B")).status_code == 404
    result = client.post(path + "/retry", headers=headers).json()
    assert calls == [left, right, right]
    assert result["inference_status"] == "COMPLETED"
    assert result["review_status"] == "PENDING"
    assert result["screened_at"] == failed["screened_at"]
    assert result["eyes"][0] == failed["eyes"][0]
    assert client.post(path + "/retry", headers=headers).status_code == 409
    history = client.get(url, headers=headers).json()["exams"]
    assert history == [dict(result, id=key)]
    pdf = client.get(path + "/report.pdf", headers=headers)
    assert pdf.content.count(b"/Subtype /Image") == 2
    reader = pytest.importorskip("pypdf").PdfReader(BytesIO(pdf.content))
    text = reader.pages[0].extract_text()
    assert "contract-only" in text and "Confidence" in text and "Pending" in text


def test_stale_attempt_is_retryable():
    from app.services.bilateral import processing, snapshot
    report = processing(b"left", b"right")
    assert snapshot(report)["inference_status"] == "PROCESSING"
    report["started_at"] = "2000-01-01T00:00:00+00:00"
    assert snapshot(report)["inference_status"] == "FAILED"
