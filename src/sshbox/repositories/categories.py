import sqlite3

from sshbox.models import Category


def _to_category(row: sqlite3.Row) -> Category:
    return Category(
        id=row["id"],
        name=row["name"],
    )


def create_category(
    conn: sqlite3.Connection,
    name: str,
) -> Category:

    cursor = conn.execute(
        """
        INSERT INTO categories (name)
        VALUES (?)
        """,
        (name,),
    )

    if cursor.lastrowid is None:
        raise RuntimeError("Category ID was not generated.")

    return Category(
        id=cursor.lastrowid,
        name=name,
    )


def get_category_by_id(
    conn: sqlite3.Connection,
    category_id: int,
) -> Category | None:

    row = conn.execute(
        """
        SELECT id, name
        FROM categories
        WHERE id = ?
        """,
        (category_id,),
    ).fetchone()

    return _to_category(row) if row is not None else None


def get_category_by_name(
    conn: sqlite3.Connection,
    name: str,
) -> Category | None:

    row = conn.execute(
        """
        SELECT id, name
        FROM categories
        WHERE name = ?
        """,
        (name,),
    ).fetchone()

    return _to_category(row) if row is not None else None


def list_categories(
    conn: sqlite3.Connection,
) -> list[Category]:

    rows = conn.execute(
        """
        SELECT id, name
        FROM categories
        ORDER BY name
        """
    ).fetchall()

    return [_to_category(row) for row in rows]


def rename_category(
    conn: sqlite3.Connection,
    category_id: int,
    new_name: str,
) -> bool:

    cursor = conn.execute(
        """
        UPDATE categories
        SET name = ?
        WHERE id = ?
        """,
        (new_name, category_id),
    )

    return cursor.rowcount == 1


def delete_category(
    conn: sqlite3.Connection,
    category_id: int,
) -> bool:

    cursor = conn.execute(
        """
        DELETE FROM categories
        WHERE id = ?
        """,
        (category_id,),
    )

    return cursor.rowcount == 1
