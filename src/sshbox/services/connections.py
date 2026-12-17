import sqlite3
from pathlib import Path
from typing import TypedDict, Unpack

from sshbox.config import DATABASE_PATH, DEFAULT_CATEGORY
from sshbox.database import get_connection
from sshbox.exceptions import (
    ConnectionAlreadyExistsError,
    ConnectionNotFoundError,
    ValidationError,
)
from sshbox.models import (
    Category,
    ConnectionDetails,
    SSHConnection,
)
from sshbox.repositories import categories as category_repo
from sshbox.repositories import connections as connection_repo
from sshbox.repositories.connections import ConnectionChanges
from sshbox.services.categories import normalize_category_name
from sshbox.validation import (
    normalize_alias,
    normalize_hostname,
    normalize_username,
    validate_identity_file,
    validate_port,
)


def _resolve_category(
    conn: sqlite3.Connection,
    name: str,
) -> Category:

    category = category_repo.get_category_by_name(
        conn,
        name,
    )

    if category is None:
        category = category_repo.create_category(
            conn,
            name,
        )

    return category


def create_connection(
    *,
    alias: str,
    hostname: str,
    username: str,
    port: int = 22,
    category: str = DEFAULT_CATEGORY,
    identity_file: str | None = None,
    db_path: Path = DATABASE_PATH,
) -> SSHConnection:

    alias = normalize_alias(alias)
    hostname = normalize_hostname(hostname)
    username = normalize_username(username)
    category = normalize_category_name(category)
    port = validate_port(port)
    identity_file = validate_identity_file(identity_file)

    with get_connection(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE")

        existing = connection_repo.get_connection_by_alias(
            conn,
            alias,
        )

        if existing is not None:
            raise ConnectionAlreadyExistsError(f"Connection '{alias}' already exists.")

        resolved_category = _resolve_category(
            conn,
            category,
        )

        return connection_repo.create_connection(
            conn,
            alias=alias,
            hostname=hostname,
            username=username,
            port=port,
            category_id=resolved_category.id,
            identity_file=identity_file,
        )


def list_connections(
    category: str | None = None,
    *,
    db_path: Path = DATABASE_PATH,
) -> list[ConnectionDetails]:

    if category is not None:
        category = normalize_category_name(category)

    with get_connection(db_path) as conn:
        return connection_repo.list_connections(
            conn,
            category=category,
        )


def get_saved_connection(
    alias: str,
    *,
    db_path: Path = DATABASE_PATH,
) -> ConnectionDetails:

    alias = normalize_alias(alias)

    with get_connection(db_path) as conn:
        conn.execute("BEGIN")

        connection = connection_repo.get_connection_by_alias(
            conn,
            alias,
        )

        if connection is None:
            raise ConnectionNotFoundError(f"Connection '{alias}' does not exist.")

        category = category_repo.get_category_by_id(
            conn,
            connection.category_id,
        )

        if category is None:
            raise RuntimeError("Connection references a missing category.")

        return ConnectionDetails(
            connection=connection,
            category_name=category.name,
        )


class ConnectionServiceChanges(TypedDict, total=False):
    alias: str
    hostname: str
    username: str
    port: int
    category: str
    identity_file: str | None


def update_connection(
    current_alias: str,
    *,
    db_path: Path = DATABASE_PATH,
    **changes: Unpack[ConnectionServiceChanges],
) -> SSHConnection:

    current_alias = normalize_alias(current_alias)

    if not changes:
        raise ValidationError("No changes supplied.")

    allowed_fields = {
        "alias",
        "hostname",
        "username",
        "port",
        "category",
        "identity_file",
    }

    unknown_fields = changes.keys() - allowed_fields

    if unknown_fields:
        raise ValidationError(f"Unknown fields: {unknown_fields}")

    validated: ConnectionChanges = {}

    if "alias" in changes:
        validated["alias"] = normalize_alias(changes["alias"])

    if "hostname" in changes:
        validated["hostname"] = normalize_hostname(changes["hostname"])

    if "username" in changes:
        validated["username"] = normalize_username(changes["username"])

    if "port" in changes:
        validated["port"] = validate_port(changes["port"])

    if "identity_file" in changes:
        validated["identity_file"] = validate_identity_file(changes["identity_file"])

    category_name = None

    if "category" in changes:
        category_name = normalize_category_name(changes["category"])

    with get_connection(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE")

        connection = connection_repo.get_connection_by_alias(
            conn,
            current_alias,
        )

        if connection is None:
            raise ConnectionNotFoundError(
                f"Connection '{current_alias}' does not exist."
            )

        if "alias" in validated:
            existing = connection_repo.get_connection_by_alias(
                conn,
                validated["alias"],
            )

            if existing is not None and existing.id != connection.id:
                raise ConnectionAlreadyExistsError(
                    f"Connection '{validated['alias']}' already exists."
                )

        if category_name is not None:
            category = _resolve_category(
                conn,
                category_name,
            )

            validated["category_id"] = category.id

        connection_repo.update_connection(
            conn,
            connection.id,
            **validated,
        )

        updated = connection_repo.get_connection_by_id(
            conn,
            connection.id,
        )

        if updated is None:
            raise RuntimeError("Updated connection could not be retrieved.")

        return updated


def delete_connection(
    alias: str,
    *,
    db_path: Path = DATABASE_PATH,
) -> None:

    alias = normalize_alias(alias)

    with get_connection(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE")

        connection = connection_repo.get_connection_by_alias(
            conn,
            alias,
        )

        if connection is None:
            raise ConnectionNotFoundError(f"Connection '{alias}' does not exist.")

        connection_repo.delete_connection(
            conn,
            connection.id,
        )
