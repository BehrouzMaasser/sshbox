import pytest

from sshbox.database import get_connection
from sshbox.exceptions import (
    CategoryAlreadyExistsError,
    CategoryNotFoundError,
    ProtectedCategoryError,
    ValidationError,
)
from sshbox.services import categories as service


def test_create_category(db_path):
    category = service.create_category(
        "  Work  ",
        db_path=db_path,
    )

    assert category.name == "work"


def test_category_stored_as_lowercase(db_path):
    category = service.create_category(
        "WoRk",
        db_path=db_path,
    )

    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT name FROM categories WHERE id = ?",
            (category.id,),
        ).fetchone()

    assert row["name"] == "work"


@pytest.mark.parametrize(
    "duplicate_name",
    ["work", "Work", "WORK", "  WoRk  "],
)
def test_duplicate_category(db_path, duplicate_name):
    service.create_category("Work", db_path=db_path)

    with pytest.raises(CategoryAlreadyExistsError):
        service.create_category(
            duplicate_name,
            db_path=db_path,
        )


def test_empty_category(db_path):
    with pytest.raises(ValidationError):
        service.create_category(
            "   ",
            db_path=db_path,
        )


def test_rename_category(db_path):
    original = service.create_category(
        "Work",
        db_path=db_path,
    )

    updated = service.rename_category(
        "WORK",
        "Private",
        db_path=db_path,
    )

    assert updated.id == original.id
    assert updated.name == "private"
    assert original.name == "work"

    categories = service.list_categories(
        db_path=db_path,
    )

    names = {category.name for category in categories}

    assert "private" in names
    assert "work" not in names


def test_delete_missing_category(db_path):
    with pytest.raises(CategoryNotFoundError):
        service.delete_category(
            "Missing",
            db_path=db_path,
        )


@pytest.mark.parametrize(
    "name",
    ["general", "General", "GENERAL", "  General  "],
)
def test_delete_default_category(db_path, name):
    with pytest.raises(ProtectedCategoryError):
        service.delete_category(
            name,
            db_path=db_path,
        )
