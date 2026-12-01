```python
"""Create or update the production administrator account.

Run from the project root. The DATABASE_URL is entered at runtime so
production credentials are never stored in source code.
"""
import os
import re
import sys
from getpass import getpass

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from werkzeug.security import generate_password_hash


EMAIL_RE = re.compile(r'^[^\s@]+@[^\s@]+\.[^\s@]+$')


def main():
    print("\n=== SheDefender Production Admin Setup ===\n")

    database_url = getpass("Paste your Neon DATABASE_URL: ").strip()
    if not database_url:
        print("DATABASE_URL is required.")
        return

    # Set this BEFORE importing the Flask app so Config uses Neon.
    os.environ["DATABASE_URL"] = database_url

    # Import only after DATABASE_URL has been set.
    from backend.app import create_app
    from backend.app.models import db, User

    name = input("Administrator full name: ").strip()
    email = input("Administrator email: ").strip().lower()
    phone = input("Phone number (optional): ").strip() or None

    if not name or not EMAIL_RE.fullmatch(email):
        print("A name and valid email address are required.")
        return

    password = getpass("Create administrator password: ")
    confirm = getpass("Confirm administrator password: ")

    if len(password) < 8 or len(password) > 128 or password != confirm:
        print("Passwords must match and contain 8 to 128 characters.")
        return

    app = create_app()

    with app.app_context():
        admins = User.query.filter_by(role="ADMIN").all()

        if len(admins) > 1:
            print("More than one ADMIN account exists. Stopping for safety.")
            return

        existing = User.query.filter(
            db.func.lower(User.email) == email
        ).first()

        if admins:
            admin = admins[0]

            if existing and existing.id != admin.id:
                print("That email is already assigned to another account.")
                return

            admin.name = name
            admin.email = email
            admin.phone = phone
            admin.password_hash = generate_password_hash(password)
            admin.is_active = True
            admin.email_verified = True
            admin.token_version = int(admin.token_version or 0) + 1

            db.session.commit()

            print("\nADMIN ACCOUNT UPDATED SUCCESSFULLY")
            print("Email:", email)
            print("Password: set successfully")
            print("Role: ADMIN")
            print("Active: True")
            return

        if existing:
            print("That email already belongs to another account.")
            return

        admin = User(
            name=name,
            email=email,
            phone=phone,
            role="ADMIN",
            is_active=True,
            email_verified=True,
            password_hash=generate_password_hash(password)
        )

        db.session.add(admin)
        db.session.commit()

        print("\nADMIN ACCOUNT CREATED SUCCESSFULLY")
        print("Email:", email)
        print("Password: set successfully")
        print("Role: ADMIN")
        print("Active: True")


if __name__ == "__main__":
    main()
```