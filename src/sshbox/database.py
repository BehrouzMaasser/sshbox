import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from sshbox.config import DATABASE_PATH, DEFAULT_CATEGORY

SCHEMA = """
CREATE TABLE IF NOT EXISTS categories (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS connections (
    id INTEGER PRIMARY KEY,
    alias TEXT NOT NULL UNIQUE,
    hostname TEXT NOT NULL,
    username TEXT NOT NULL,
    port INTEGER NOT NULL DEFAULT 22
        CHECK (port BETWEEN 1 AND 65535),
    category_id INTEGER NOT NULL,
    identity_file TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (category_id)
        REFERENCES categories(id)
        ON DELETE CASCADE
);
"""


@contextmanager
def get_connection(
    db_path: Path = DATABASE_PATH,
) -> Iterator[sqlite3.Connection]:

    db_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    connection = sqlite3.connect(db_path)

    try:
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")

        yield connection

        connection.commit()

    except BaseException:
        connection.rollback()
        raise

    finally:
        connection.close()


def initialize_database(
    db_path: Path = DATABASE_PATH,
) -> None:

    with get_connection(db_path) as connection:
        connection.executescript(SCHEMA)

        connection.execute(
            """
            INSERT INTO categories (name)
            VALUES (?)
            ON CONFLICT(name) DO NOTHING
            """,
            (DEFAULT_CATEGORY,),
        )
