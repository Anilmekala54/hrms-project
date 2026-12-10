"""EMERGENCY ONLY: set a new password for an Admin account from the server.

Use this only when the normal ways don't work: the Admin can't receive email
(lost mailbox, SMTP not set up) so "Forgot password?" is no help.

Run on the server, from the backend folder, with the venv active:

    python -m scripts.reset_admin_password
    python -m scripts.reset_admin_password --email admin@yourcompany.com
    python -m scripts.reset_admin_password --email admin@yourcompany.com --activate   # also re-enable a deactivated Admin

You are asked for the new password twice (hidden) and must type YES to confirm.
The password is never printed or logged. Every existing session of that
account is signed out, and its pending reset / email-change links are cancelled.
No other data is touched.
"""

import argparse
import getpass
import sys

from email_validator import EmailNotValidError, validate_email
from sqlalchemy import select

from app.database import SessionLocal
from app.models import User
from app.models.enums import UserRole
from app.schemas.common import check_password_rules
from app.services.account_service import set_password


def _fail(message: str) -> None:
    raise SystemExit(f"Error: {message}")


def _normalize(email: str) -> str:
    try:
        return validate_email(email.strip(), check_deliverability=False).normalized.lower()
    except EmailNotValidError as error:
        _fail(str(error))


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Emergency password reset for an Admin account.")
    parser.add_argument("--email", help="the Admin's sign-in email (asked for if left out)")
    parser.add_argument("--activate", action="store_true", help="also re-activate the account if it was deactivated")
    args = parser.parse_args(argv)

    email = _normalize(args.email or input("Admin sign-in email: "))

    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.email == email))
        if user is None or user.role != UserRole.ADMIN:
            _fail(f"no Admin account uses {email}.")
        if not user.is_active and not args.activate:
            _fail("this Admin account is deactivated. Add --activate to re-enable it as well.")

        password = getpass.getpass("New password: ")
        if getpass.getpass("Confirm new password: ") != password:
            _fail("passwords do not match. Nothing was changed.")
        try:
            check_password_rules(password)
        except ValueError as error:
            _fail(f"{error}. Nothing was changed.")

        action = "reset the password" + (" and re-activate" if not user.is_active else "")
        answer = input(f"This will {action} for {email} and sign out all of its sessions.\n"
                       "Type YES to continue: ")
        if answer.strip() != "YES":
            print("Cancelled. Nothing was changed.")
            return

        set_password(user, password, temporary=False)
        user.is_active = True
        db.commit()
        print(f"Done. {email} can now sign in with the new password. All old sessions were signed out.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit("\nCancelled. Nothing was changed.")
