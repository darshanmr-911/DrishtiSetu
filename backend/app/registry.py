"""Facility-scoped registry. Explicit configuration required before use."""

from functools import lru_cache
from datetime import datetime, timezone
from uuid import uuid4

import sqlalchemy as sa
from fastapi import HTTPException
from sqlalchemy import Column as C, String as S

from app.config import settings

metadata = sa.MetaData()


def identifier():
    return C("id", S(36), primary_key=True, default=lambda: str(uuid4()))


def facility():
    return C("facility", S(64), nullable=False, index=True)


accounts = sa.Table(
    "accounts",
    metadata,
    identifier(),
    facility(),
    C("username", S(80), unique=True, nullable=False),
    C("password_hash", S, nullable=False),
    C("role", S, nullable=False),
    C("active", sa.Boolean, nullable=False, default=True),
)

patients = sa.Table(
    "patients",
    metadata,
    identifier(),
    facility(),
    C("consent_at", sa.DateTime(timezone=True), nullable=False),
    C("details", sa.LargeBinary, nullable=False),
)

exams = sa.Table(
    "exams",
    metadata,
    identifier(),
    facility(),
    C("patient", sa.ForeignKey("patients.id"), nullable=False, index=True),
    C("created", sa.DateTime(timezone=True), nullable=False),
    C("state", S, nullable=False),
    C("report", sa.LargeBinary, nullable=False),
    C("left_image", sa.LargeBinary, nullable=False),
    C("right_image", sa.LargeBinary, nullable=False),
)

events = sa.Table(
    "events",
    metadata,
    identifier(),
    facility(),
    C("actor", sa.ForeignKey("accounts.id"), nullable=False),
    C("action", S, nullable=False),
    C("target", S(36), nullable=False, index=True),
    C("created", sa.DateTime(timezone=True), nullable=False),
    C("notes", sa.LargeBinary),
)


def now():
    return datetime.now(timezone.utc)


@lru_cache
def engine():
    if not settings.database_url:
        raise HTTPException(503, "Registry unavailable")
    return sa.create_engine(
        settings.database_url, hide_parameters=True, pool_pre_ping=True
    )


def connection():
    with engine().connect() as db:
        yield db
        db.commit()
