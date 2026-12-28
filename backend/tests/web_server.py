"""Isolated loopback API for Playwright. No clinical data or external services."""
import os
import secrets
from tempfile import TemporaryDirectory
from cryptography.fernet import Fernet
from alembic import command
from alembic.config import Config
from argon2 import PasswordHasher
import uvicorn

if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        os.environ.update(DATABASE_URL=f"sqlite:///{folder}/web.db", JWT_SECRET=secrets.token_hex(32),
            RECORD_KEY=Fernet.generate_key().decode(), MODEL_VERSION="technical-check-only",
            MATLAB_MODE="disabled", GEMINI_EXPLANATION_ENABLED="false", HOSPITAL_DIRECTORY="")
        from app.registry import accounts, engine
        command.upgrade(Config("alembic.ini"), "head")
        hashed=PasswordHasher().hash(os.environ["E2E_PASSWORD"])
        with engine().begin() as db:
            for role in ["worker","ophthalmologist","district","admin"]:
                db.execute(accounts.insert().values(username=role,password_hash=hashed,facility="Fixture",role=role))
        uvicorn.run("app.main:app",host="127.0.0.1",port=18219,access_log=False)
