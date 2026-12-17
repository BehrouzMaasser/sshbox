from sshbox.config import DATABASE_PATH
from sshbox.database import get_connection
from sshbox.services.categories import normalize_category_name
from sshbox.validation import normalize_alias


def main():
    if not DATABASE_PATH.is_file():
        print("No existing database to migrate.")
        return

    with get_connection() as conn:
        conn.execute("BEGIN IMMEDIATE")

        categories = conn.execute("SELECT id, name FROM categories").fetchall()

        connections = conn.execute("SELECT id, alias FROM connections").fetchall()

        category_updates = [
            (normalize_category_name(row["name"]), row["id"]) for row in categories
        ]

        alias_updates = [
            (normalize_alias(row["alias"]), row["id"]) for row in connections
        ]

        category_names = [name for name, _ in category_updates]

        aliases = [alias for alias, _ in alias_updates]

        if len(category_names) != len(set(category_names)):
            raise ValueError("Category names conflict after normalization.")

        if len(aliases) != len(set(aliases)):
            raise ValueError("Connection aliases conflict after normalization.")

        conn.executemany(
            "UPDATE categories SET name = ? WHERE id = ?",
            category_updates,
        )

        conn.executemany(
            "UPDATE connections SET alias = ? WHERE id = ?",
            alias_updates,
        )

    print("Normalization completed.")


if __name__ == "__main__":
    main()
