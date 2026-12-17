from pathlib import Path

from sshbox.config import DATABASE_PATH, DEFAULT_CATEGORY
from sshbox.database import get_connection
from sshbox.exceptions import (
    CategoryAlreadyExistsError,
    CategoryDeletionRequiresConfirmation,
    CategoryNotFoundError,
    ProtectedCategoryError,
    ValidationError,
)
from sshbox.models import Category
from sshbox.repositories import categories as category_repo
from sshbox.repositories import connections as connection_repo


def normalize_category_name(name: str) -> str:
    if not isinstance(name, str):
        raise ValidationError("Category name must be a string.")

    name = name.strip().lower()

    if not name:
        raise ValidationError("Category name cannot be empty.")

    return name


def create_category(
    name: str,
    *,
    db_path: Path = DATABASE_PATH,
) -> Category:

    name = normalize_category_name(name)

    with get_connection(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE")

        existing = category_repo.get_category_by_name(
            conn,
            name,
        )

        if existing is not None:
            raise CategoryAlreadyExistsError(f"Category '{name}' already exists.")

        return category_repo.create_category(
            conn,
            name,
        )


def list_categories(
    *,
    db_path: Path = DATABASE_PATH,
) -> list[Category]:

    with get_connection(db_path) as conn:
        return category_repo.list_categories(conn)


def rename_category(
    name: str,
    new_name: str,
    *,
    db_path: Path = DATABASE_PATH,
) -> Category:

    name = normalize_category_name(name)
    new_name = normalize_category_name(new_name)

    with get_connection(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE")

        category = category_repo.get_category_by_name(
            conn,
            name,
        )

        if category is None:
            raise CategoryNotFoundError(f"Category '{name}' does not exist.")

        if category.name == DEFAULT_CATEGORY:
            raise ProtectedCategoryError("The General category cannot be renamed.")

        existing = category_repo.get_category_by_name(
            conn,
            new_name,
        )

        if existing is not None and existing.id != category.id:
            raise CategoryAlreadyExistsError(f"Category '{new_name}' already exists.")

        category_repo.rename_category(
            conn,
            category.id,
            new_name,
        )

        return Category(
            id=category.id,
            name=new_name,
        )


def delete_category(
    name: str,
    *,
    confirmed_aliases: tuple[str, ...] | None = None,
    db_path: Path = DATABASE_PATH,
) -> int:

    name = normalize_category_name(name)

    with get_connection(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE")

        category = category_repo.get_category_by_name(
            conn,
            name,
        )

        if category is None:
            raise CategoryNotFoundError(f"Category '{name}' does not exist.")

        if category.name == DEFAULT_CATEGORY:
            raise ProtectedCategoryError("The General category cannot be deleted.")

        connections = connection_repo.list_connections(
            conn,
            category=name,
        )

        aliases = tuple(details.connection.alias for details in connections)

        if aliases and confirmed_aliases != aliases:
            raise CategoryDeletionRequiresConfirmation(
                name=name,
                aliases=aliases,
            )

        category_repo.delete_category(
            conn,
            category.id,
        )

        return len(aliases)
