"""Local operator command. Never accept passwords on the command line."""

import argparse
from getpass import getpass
from argon2 import PasswordHasher
from app.registry import accounts, engine


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("username")
    parser.add_argument("facility")
    parser.add_argument(
        "role", choices=["worker", "ophthalmologist", "district", "admin"]
    )
    args = parser.parse_args()
    password = getpass()
    if len(password) < 14 or password != getpass("Confirm password: "):
        parser.error("Use matching passwords with at least 14 characters")
    with engine().begin() as db:
        db.execute(
            accounts.insert().values(
                **vars(args), password_hash=PasswordHasher().hash(password)
            )
        )


if __name__ == "__main__":
    main()
