"""Loopback-only, temporary research workspace with user-chosen credentials."""

import argparse
from pathlib import Path
import sys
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
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8000)
    models = parser.add_mutually_exclusive_group()
    models.add_argument("--research-model-dir", type=Path)
    models.add_argument(
        "--compiled-model-version",
        help="Enable installed retinasathimodel with this version",
    )
    args = parser.parse_args()
    version = (args.compiled_model_version or "").strip()
    if args.compiled_model_version is not None and not version:
        parser.error("Provide the installed model version")
    if args.research_model_dir:
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    password = getpass("Temporary demo password (14+ characters): ")
    if len(password) < 14 or password != getpass("Confirm temporary password: "):
        raise SystemExit("Use a matching password of at least 14 characters.")
    with TemporaryDirectory() as folder:
        os.environ.update(
            DATABASE_URL=f"sqlite:///{folder}/demo.db",
            JWT_SECRET=token_hex(32),
            RECORD_KEY=Fernet.generate_key().decode(),
            MATLAB_MODE="compiled" if version else "disabled",
            MODEL_VERSION=version,
            RESEARCH_MODEL_DIR=str(args.research_model_dir.resolve())
            if args.research_model_dir
            else "",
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
        uvicorn.run("app.main:app", host="127.0.0.1", port=args.port, access_log=False)


if __name__ == "__main__":
    main()
