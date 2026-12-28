"""Loopback-only, temporary research workspace with user-chosen credentials."""

import os
from getpass import getpass
from secrets import token_hex
from tempfile import TemporaryDirectory

import uvicorn
from alembic import command
from alembic.config import Config
from argon2 import PasswordHasher
from cryptography.fernet import Fernet


def main():
    password = getpass("Temporary demo password (14+ characters): ")
    if len(password) < 14 or password != getpass("Confirm temporary password: "):
        raise SystemExit("Use a matching password of at least 14 characters.")
    with TemporaryDirectory() as folder:
        os.environ.update(
            DATABASE_URL=f"sqlite:///{folder}/demo.db",
            JWT_SECRET=token_hex(32),
            RECORD_KEY=Fernet.generate_key().decode(),
            MATLAB_MODE="disabled",
            GEMINI_EXPLANATION_ENABLED="false",
            HOSPITAL_DIRECTORY="",
        )
        from app.registry import accounts, engine

        command.upgrade(Config("alembic.ini"), "head")
        with engine().begin() as db:
            for role in ("worker", "ophthalmologist", "district", "admin"):
                db.execute(
                    accounts.insert().values(
                        username=role,
                        role=role,
                        facility="Sandbox",
                        password_hash=PasswordHasher().hash(password),
                    )
                )
        print("Temporary demo only. Stop with Ctrl+C. Server records expire on exit.")
        uvicorn.run("app.main:app", host="127.0.0.1", port=8000, access_log=False)


if __name__ == "__main__":
    main()
