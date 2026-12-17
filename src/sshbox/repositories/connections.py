import sqlite3
from typing import TypedDict, Unpack

from sshbox.models import (
    ConnectionDetails,
    SSHConnection,
)


class ConnectionChanges(TypedDict, total=False):
    alias: str
    hostname: str
    username: str
    port: int
    category_id: int
    identity_file: str | None


def _to_connection(row: sqlite3.Row) -> SSHConnection:
    return SSHConnection(
        id=row["id"],
        alias=row["alias"],
        hostname=row["hostname"],
        username=row["username"],
        port=row["port"],
        category_id=row["category_id"],
        identity_file=row["identity_file"],
        created_at=row["created_at"],
    )


def get_connection_by_id(
    conn: sqlite3.Connection,
    connection_id: int,
) -> SSHConnection | None:

    row = conn.execute(
        """
        SELECT *
        FROM connections
        WHERE id = ?
        """,
        (connection_id,),
    ).fetchone()

    return _to_connection(row) if row is not None else None


def get_connection_by_alias(
    conn: sqlite3.Connection,
    alias: str,
) -> SSHConnection | None:

    row = conn.execute(
        """
        SELECT *
        FROM connections
        WHERE alias = ?
        """,
        (alias,),
    ).fetchone()

    return _to_connection(row) if row is not None else None


def create_connection(
    conn: sqlite3.Connection,
    *,
    alias: str,
    hostname: str,
    username: str,
    category_id: int,
    port: int = 22,
    identity_file: str | None = None,
) -> SSHConnection:

    cursor = conn.execute(
        """
        INSERT INTO connections (
            alias,
            hostname,
            username,
            port,
            category_id,
            identity_file
        )
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            alias,
            hostname,
            username,
            port,
            category_id,
            identity_file,
        ),
    )

    if cursor.lastrowid is None:
        raise RuntimeError("Connection ID was not generated.")

    connection = get_connection_by_id(
        conn,
        cursor.lastrowid,
    )

    if connection is None:
        raise RuntimeError("Created connection could not be retrieved.")

    return connection


def list_connections(
    conn: sqlite3.Connection,
    category: str | None = None,
) -> list[ConnectionDetails]:

    query = """
        SELECT
            c.*,
            cat.name AS category_name
        FROM connections AS c
        JOIN categories AS cat
            ON c.category_id = cat.id
    """

    params = []

    if category is not None:
        query += " WHERE cat.name = ?"
        params.append(category)

    query += " ORDER BY c.alias"

    rows = conn.execute(
        query,
        params,
    ).fetchall()

    return [
        ConnectionDetails(
            connection=_to_connection(row),
            category_name=row["category_name"],
        )
        for row in rows
    ]


UPDATABLE_FIELDS = (
    "alias",
    "hostname",
    "username",
    "port",
    "category_id",
    "identity_file",
)


def update_connection(
    conn: sqlite3.Connection,
    connection_id: int,
    **changes: Unpack[ConnectionChanges],
) -> bool:

    if not changes:
        raise ValueError("No changes supplied.")

    unknown_fields = changes.keys() - set(UPDATABLE_FIELDS)

    if unknown_fields:
        raise ValueError(f"Unknown connection fields: {unknown_fields}")

    fields = [field for field in UPDATABLE_FIELDS if field in changes]

    assignments = ", ".join(f"{field} = ?" for field in fields)

    values = [changes[field] for field in fields]

    query = f"""
        UPDATE connections
        SET {assignments}
        WHERE id = ?
    """

    cursor = conn.execute(
        query,
        (*values, connection_id),
    )

    return cursor.rowcount == 1


def delete_connection(
    conn: sqlite3.Connection,
    connection_id: int,
) -> bool:

    cursor = conn.execute(
        """
        DELETE FROM connections
        WHERE id = ?
        """,
        (connection_id,),
    )

    return cursor.rowcount == 1
