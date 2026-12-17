import pytest

from sshbox.exceptions import (
    CategoryDeletionRequiresConfirmation,
    ConnectionAlreadyExistsError,
    ConnectionNotFoundError,
    ValidationError,
)
from sshbox.services import categories as category_service
from sshbox.services import connections as service


def test_create_connection(db_path):
    connection = service.create_connection(
        alias="  MY-VPS  ",
        hostname="203.0.113.10",
        username="root",
        category="Work",
        db_path=db_path,
    )

    assert connection.alias == "my-vps"
    assert connection.port == 22

    details = service.get_saved_connection(
        "my-vps",
        db_path=db_path,
    )

    assert details.category_name == "work"


def test_duplicate_alias(db_path, saved_connection):
    with pytest.raises(ConnectionAlreadyExistsError):
        service.create_connection(
            alias="MY-VPS",
            hostname="203.0.113.20",
            username="admin",
            category="Work",
            db_path=db_path,
        )

    names = {
        category.name
        for category in category_service.list_categories(
            db_path=db_path,
        )
    }

    assert "work" not in names


def test_filter_by_category(db_path, saved_connection):
    matching = service.list_connections(
        "Personal",
        db_path=db_path,
    )

    nonmatching = service.list_connections(
        "Unknown",
        db_path=db_path,
    )

    assert len(matching) == 1
    assert matching[0].connection.alias == "my-vps"
    assert nonmatching == []


def test_partial_update(db_path, saved_connection):
    updated = service.update_connection(
        "my-vps",
        port=2222,
        db_path=db_path,
    )

    assert updated.port == 2222
    assert updated.hostname == saved_connection.hostname
    assert updated.username == saved_connection.username
    assert updated.identity_file == saved_connection.identity_file


def test_clear_identity_file(db_path, saved_connection):
    updated = service.update_connection(
        "my-vps",
        identity_file=None,
        db_path=db_path,
    )

    assert updated.identity_file is None


def test_invalid_update(db_path, saved_connection):
    with pytest.raises(ValidationError):
        service.update_connection(
            "my-vps",
            port=99999,
            category="Work",
            db_path=db_path,
        )

    details = service.get_saved_connection(
        "my-vps",
        db_path=db_path,
    )

    assert details.connection.port == 22
    assert details.category_name == "personal"

    names = {
        category.name
        for category in category_service.list_categories(
            db_path=db_path,
        )
    }

    assert "work" not in names


def test_delete_connection(db_path, saved_connection):
    service.delete_connection(
        "my-vps",
        db_path=db_path,
    )

    with pytest.raises(ConnectionNotFoundError):
        service.get_saved_connection(
            "my-vps",
            db_path=db_path,
        )

    names = {
        category.name
        for category in category_service.list_categories(
            db_path=db_path,
        )
    }

    assert "personal" in names


def test_category_deletion_confirmation(
    db_path,
    saved_connection,
):
    with pytest.raises(CategoryDeletionRequiresConfirmation) as exc_info:
        category_service.delete_category(
            "Personal",
            db_path=db_path,
        )

    assert exc_info.value.aliases == ("my-vps",)

    # Nothing has been deleted yet.
    assert len(service.list_connections(db_path=db_path)) == 1

    deleted_count = category_service.delete_category(
        "Personal",
        confirmed_aliases=exc_info.value.aliases,
        db_path=db_path,
    )

    assert deleted_count == 1

    assert service.list_connections(db_path=db_path) == []


def test_category_deletion_rechecks_aliases(
    db_path,
    saved_connection,
):
    with pytest.raises(CategoryDeletionRequiresConfirmation) as first_error:
        category_service.delete_category(
            "Personal",
            db_path=db_path,
        )

    # Simulate another command creating a connection
    # while the user is deciding.
    service.create_connection(
        alias="another-vps",
        hostname="203.0.113.20",
        username="root",
        category="Personal",
        db_path=db_path,
    )

    with pytest.raises(CategoryDeletionRequiresConfirmation) as second_error:
        category_service.delete_category(
            "Personal",
            confirmed_aliases=first_error.value.aliases,
            db_path=db_path,
        )

    assert second_error.value.aliases == (
        "another-vps",
        "my-vps",
    )

    assert len(service.list_connections(db_path=db_path)) == 2


def test_rollback_after_category_creation(
    db_path,
    monkeypatch,
):
    import sqlite3

    from sshbox.repositories import connections as connection_repo

    def failing_insert(*args, **kwargs):
        raise sqlite3.OperationalError("Simulated insertion failure")

    monkeypatch.setattr(
        connection_repo,
        "create_connection",
        failing_insert,
    )

    with pytest.raises(sqlite3.OperationalError):
        service.create_connection(
            alias="new-vps",
            hostname="203.0.113.10",
            username="root",
            category="Temporary",
            db_path=db_path,
        )

    names = {
        category.name
        for category in category_service.list_categories(
            db_path=db_path,
        )
    }

    assert "temporary" not in names

    assert service.list_connections(db_path=db_path) == []
