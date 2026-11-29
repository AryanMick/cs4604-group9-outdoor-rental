"""Generate fresh-database demo logins without any source-controlled password."""
from __future__ import annotations

from contextlib import contextmanager
import json
import os
from pathlib import Path
import re
import secrets
import tempfile

from werkzeug.security import generate_password_hash


# Admin person rows 2..20 support historical access/privilege assignment examples.
# They are not login users. Only the first admin receives a bootstrap login; any
# later admin login must be created through the protected /new_admin interface.
DEMO_ROLES = (
    ("CUSTOMER", "customer", "customer_id"),
    ("EMPLOYEE", "employee", "employee_id"),
    ("MANAGER", "manager", "manager_id"),
    ("ADMIN", "admin", "admin_id"),
)


def credentials_path(config_file: Path, database: str) -> Path:
    """Keep each database's initial credentials beside its private config file."""
    if not re.fullmatch(r"[A-Za-z0-9_]+", database):
        raise ValueError("Invalid database name for the private credentials file.")
    return Path(config_file).with_name(f"demo_credentials_{database}.json")


@contextmanager
def seed_demo_accounts(connection, config_file: Path, database: str):
    """Stage demo accounts and a private file inside the caller's transaction.

    The caller must commit the connection inside this context and roll back on
    failure. Publishing the file uses an atomic, no-overwrite link. Any failure
    inside the context (including commit failure) removes the newly created file.
    Existing accounts and existing credential files are never overwritten.
    """
    with connection.cursor() as cursor:
        cursor.execute("SELECT COUNT(*) FROM auth_account")
        already_seeded = cursor.fetchone()[0] != 0
    if already_seeded:
        yield None
        return

    destination = credentials_path(config_file, database)
    if os.path.lexists(destination):
        raise FileExistsError(
            "A private credentials file already exists for this database. "
            "No credentials were overwritten; choose a new empty database."
        )

    accounts = []
    passwords = set()
    with connection.cursor() as cursor:
        for role, table, person_key in DEMO_ROLES:
            # All identifiers come from the fixed role mapping above.
            limit = " LIMIT 1" if role == "ADMIN" else ""
            cursor.execute(f"SELECT {person_key}, first_name, last_name FROM {table} ORDER BY {person_key}{limit}")
            for person_id, first_name, last_name in cursor.fetchall():
                password = secrets.token_urlsafe(32)
                while password in passwords:
                    password = secrets.token_urlsafe(32)
                passwords.add(password)
                email = f"{first_name}{last_name}@gmail.com".lower()
                cursor.execute(
                    f"INSERT INTO auth_account (email, password_hash, role, {person_key}) VALUES (%s, %s, %s, %s)",
                    (email, generate_password_hash(password), role, person_id),
                )
                accounts.append({"email": email, "password": password, "role": role, person_key: person_id})

    # mkstemp creates a private 0600 file from the outset, before any secret is
    # written. A same-directory hard link publishes the complete file atomically
    # and fails if another file (including a symlink) already uses the name.
    descriptor, temporary_name = tempfile.mkstemp(prefix=".demo_credentials_", suffix=".tmp", dir=destination.parent)
    temporary = Path(temporary_name)
    published = False
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as credential_file:
            json.dump({
                "database": database,
                "accounts": accounts,
                "note": "Initial demo passwords only. Password changes in the app do not update this file.",
            }, credential_file, indent=2)
            credential_file.write("\n")
            credential_file.flush()
            os.fsync(credential_file.fileno())
        os.link(temporary, destination)
        published = True
        yield destination
    except BaseException:
        if published:
            destination.unlink(missing_ok=True)
        raise
    finally:
        temporary.unlink(missing_ok=True)
