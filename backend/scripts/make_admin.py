"""
Grant (or revoke) the admin role for an existing user.

Usage (from backend/):
    python -m scripts.make_admin user@example.com
    python -m scripts.make_admin user@example.com --revoke
"""

import sys

from sqlalchemy import select

from app.db.session import SessionLocal
from app.models.user import User


def main() -> None:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1:
        raise SystemExit("Usage: python -m scripts.make_admin EMAIL [--revoke]")
    role = "user" if "--revoke" in sys.argv else "admin"

    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.email == args[0].lower()))
        if user is None:
            raise SystemExit(f"No user with email {args[0]}. Register first.")
        user.role = role
        db.commit()
        print(f"{user.email} is now '{role}'.")


if __name__ == "__main__":
    main()
