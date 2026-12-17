import sqlite3

import pytest

from sshbox.config import DEFAULT_CATEGORY
from sshbox.database import (
    get_connection,
    initialize_database,
)
from sshbox.repositories import categories as repo


def test_database_exists(db_path):
    assert db_path.is_file()


def test_default_category_exists(db_path):
    with get_connection(db_path) as conn:
        category = repo.get_category_by_name(
            conn,
            DEFAULT_CATEGORY,
        )

        assert category is not None


def test_initialization_is_idempotent(db_path):
    initialize_database(db_path)
    initialize_database(db_path)

    with get_connection(db_path) as conn:
        categories = repo.list_categories(conn)

    assert len(categories) == 1
    assert categories[0].name == DEFAULT_CATEGORY


def test_foreign_keys_enabled(db_path):
    with get_connection(db_path) as conn:
        row = conn.execute("PRAGMA foreign_keys").fetchone()

        assert row[0] == 1


def test_transaction_rollback(db_path):
    with pytest.raises(sqlite3.IntegrityError):
        with get_connection(db_path) as conn:
            repo.create_category(conn, "Work")

            repo.create_category(
                conn,
                DEFAULT_CATEGORY,
            )

    with get_connection(db_path) as conn:
        assert (
            repo.get_category_by_name(
                conn,
                "Work",
            )
            is None
        )


def test_transaction_commit(db_path):
    with get_connection(db_path) as conn:
        repo.create_category(conn, "Work")

    with get_connection(db_path) as conn:
        category = repo.get_category_by_name(
            conn,
            "Work",
        )

    assert category is not None
    assert category.name == "Work"
