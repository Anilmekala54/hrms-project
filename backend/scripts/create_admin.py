"""Create the first admin (or HR) login account.

Run from the backend folder with the venv active:

    python -m scripts.create_admin --email admin@yourcompany.com

You will be asked for the password twice (input is hidden).
For automated setups the password can come from the ADMIN_PASSWORD
environment variable instead of the prompt.
"""

import argparse
import getpass
import os
import sys

from email_validator import EmailNotValidError, validate_email
from sqlalchemy import select

from app.core.security import MAX_PASSWORD_BYTES, hash_password
from app.database import SessionLocal
from app.models import User
from app.models.enums import UserRole

MIN_PASSWORD_LENGTH = 8


def read_password() -> str:
    from_env = os.environ.get("ADMIN_PASSWORD")
    if from_env:
        return from_env
    first = getpass.getpass("Password: ")
    second = getpass.getpass("Confirm password: ")
    if first != second:
        sys.exit("Error: passwords do not match.")
    return first


def main() -> None:
    parser = argparse.ArgumentParser(description="Create an admin or HR account.")
    parser.add_argument("--email", required=True)
    parser.add_argument("--role", choices=["admin", "hr"], default="admin")
    args = parser.parse_args()

    try:
        email = validate_email(args.email.strip(), check_deliverability=False).normalized.lower()
    except EmailNotValidError as error:
        sys.exit(f"Error: {error}")

    password = read_password()
    if len(password) < MIN_PASSWORD_LENGTH:
        sys.exit(f"Error: password must be at least {MIN_PASSWORD_LENGTH} characters.")
    if len(password.encode("utf-8")) > MAX_PASSWORD_BYTES:
        sys.exit(f"Error: password must be at most {MAX_PASSWORD_BYTES} bytes.")

    with SessionLocal() as db:
        if db.scalar(select(User).where(User.email == email)):
            sys.exit(f"Error: an account with email {email} already exists.")

        user = User(
            email=email,
            password_hash=hash_password(password),
            role=UserRole(args.role),
            is_active=True,
        )
        db.add(user)
        db.commit()
        print(f"Created {args.role} account: {email} (id {user.id})")


if __name__ == "__main__":
    main()
