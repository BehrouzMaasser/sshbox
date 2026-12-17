import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table
from rich.text import Text

from sshbox.config import DATABASE_PATH, DEFAULT_CATEGORY
from sshbox.database import initialize_database
from sshbox.exceptions import (
    CategoryDeletionRequiresConfirmation,
    SSHBoxError,
    ValidationError,
)
from sshbox.services import categories as category_service
from sshbox.services import connections as connection_service
from sshbox.services.connections import ConnectionServiceChanges
from sshbox.ssh import run_ssh

app = typer.Typer(
    no_args_is_help=True,
)

categories_app = typer.Typer(
    help="Manage connection categories.",
    no_args_is_help=True,
)

app.add_typer(
    categories_app,
    name="categories",
)

console = Console()
error_console = Console(stderr=True)


@app.callback()
def main(
    ctx: typer.Context,
    db_path: Path = typer.Option(
        DATABASE_PATH,
        "--db-path",
        envvar="SSHBOX_DB_PATH",
        help="Path to the SSHBox database.",
    ),
) -> None:
    """Manage and connect to your saved SSH servers."""

    ctx.obj = db_path.expanduser()


@contextmanager
def command_scope(
    ctx: typer.Context,
) -> Iterator[Path]:

    db_path = ctx.find_root().obj

    try:
        initialize_database(db_path)

        yield db_path

    except SSHBoxError as error:
        error_console.print(
            f"Error: {error}",
            style="red",
            markup=False,
        )

        raise typer.Exit(code=1)

    except (sqlite3.Error, OSError) as error:
        error_console.print(
            f"Storage error: {error}",
            style="red",
            markup=False,
        )

        raise typer.Exit(code=1)


@app.command("add")
def add_connection(
    ctx: typer.Context,
    alias: str,
    hostname: str = typer.Option(..., "--hostname", "-H"),
    username: str = typer.Option(..., "--username", "-u"),
    port: int = typer.Option(22, "--port", "-p"),
    category: str = typer.Option(DEFAULT_CATEGORY, "--category", "-c"),
    identity_file: str | None = typer.Option(None, "--identity-file", "-i"),
) -> None:
    """Save a new SSH connection."""

    with command_scope(ctx) as db_path:
        connection = connection_service.create_connection(
            alias=alias,
            hostname=hostname,
            username=username,
            port=port,
            category=category,
            identity_file=identity_file,
            db_path=db_path,
        )

        console.print(
            f"Connection '{connection.alias}' saved.",
            style="green",
            markup=False,
        )


@app.command("list")
def list_connections(
    ctx: typer.Context,
    category: str | None = typer.Option(None, "--category", "-c"),
) -> None:
    """Display saved SSH connections."""

    with command_scope(ctx) as db_path:
        connections = connection_service.list_connections(
            category=category,
            db_path=db_path,
        )

        if not connections:
            console.print("No connections found.")
            return

        table = Table(title="Saved SSH Connections")

        table.add_column("Alias", style="cyan")
        table.add_column("Hostname")
        table.add_column("Username")
        table.add_column("Port", justify="right")
        table.add_column("Category", style="magenta")

        for details in connections:
            connection = details.connection

            table.add_row(
                Text(connection.alias),
                Text(connection.hostname),
                Text(connection.username),
                str(connection.port),
                Text(details.category_name),
            )

        console.print(table)


@app.command("show")
def show_connection(
    ctx: typer.Context,
    alias: str,
) -> None:
    """Display details of a saved connection."""

    with command_scope(ctx) as db_path:
        details = connection_service.get_saved_connection(
            alias,
            db_path=db_path,
        )

        connection = details.connection

        table = Table(title="Connection Details")

        table.add_column("Field", style="cyan")
        table.add_column("Value")

        fields = {
            "Alias": connection.alias,
            "Hostname": connection.hostname,
            "Username": connection.username,
            "Port": str(connection.port),
            "Category": details.category_name,
            "Identity file": connection.identity_file or "Not set",
            "Created at (UTC)": connection.created_at,
        }

        for field, value in fields.items():
            table.add_row(field, Text(value))

        console.print(table)


@app.command("edit")
def edit_connection(
    ctx: typer.Context,
    alias: str,
    new_alias: str | None = typer.Option(None, "--alias"),
    hostname: str | None = typer.Option(None, "--hostname", "-H"),
    username: str | None = typer.Option(None, "--username", "-u"),
    port: int | None = typer.Option(None, "--port", "-p"),
    category: str | None = typer.Option(None, "--category", "-c"),
    identity_file: str | None = typer.Option(None, "--identity-file", "--if", "-i"),
    clear_identity_file: bool = typer.Option(False, "--clear-identity-file", "--cif"),
) -> None:
    """Update an existing SSH connection."""

    with command_scope(ctx) as db_path:
        if clear_identity_file and identity_file is not None:
            raise ValidationError(
                "Cannot set and clear the identity file at the same time."
            )

        changes: ConnectionServiceChanges = {}

        if new_alias is not None:
            changes["alias"] = new_alias

        if hostname is not None:
            changes["hostname"] = hostname

        if username is not None:
            changes["username"] = username

        if port is not None:
            changes["port"] = port

        if category is not None:
            changes["category"] = category

        if identity_file is not None:
            changes["identity_file"] = identity_file

        if clear_identity_file:
            changes["identity_file"] = None

        connection = connection_service.update_connection(
            alias,
            db_path=db_path,
            **changes,
        )

        console.print(
            f"Connection '{connection.alias}' updated.",
            style="green",
            markup=False,
        )


@app.command("remove")
def remove_connection(
    ctx: typer.Context,
    alias: str,
) -> None:
    """Remove a saved SSH connection."""

    with command_scope(ctx) as db_path:
        details = connection_service.get_saved_connection(
            alias,
            db_path=db_path,
        )

        saved_alias = details.connection.alias

        confirmed = typer.confirm(
            f"Remove connection '{saved_alias}'?",
            default=False,
        )

        if not confirmed:
            console.print("Operation cancelled.")
            return

        connection_service.delete_connection(
            saved_alias,
            db_path=db_path,
        )

        console.print(
            f"Connection '{saved_alias}' removed.",
            style="green",
            markup=False,
        )


@categories_app.command("add")
def add_category(
    ctx: typer.Context,
    name: str,
) -> None:
    """Create a new category."""

    with command_scope(ctx) as db_path:
        category = category_service.create_category(
            name,
            db_path=db_path,
        )

        console.print(
            f"Category '{category.name}' created.",
            style="green",
            markup=False,
        )


@categories_app.command("list")
def list_categories(
    ctx: typer.Context,
) -> None:
    """Display all categories."""

    with command_scope(ctx) as db_path:
        categories = category_service.list_categories(
            db_path=db_path,
        )

        table = Table(title="Categories")
        table.add_column("Name", style="cyan")

        for category in categories:
            table.add_row(Text(category.name))

        console.print(table)


@categories_app.command("rename")
def rename_category(
    ctx: typer.Context,
    name: str,
    new_name: str,
) -> None:
    """Rename an existing category."""

    with command_scope(ctx) as db_path:
        category = category_service.rename_category(
            name,
            new_name,
            db_path=db_path,
        )

        console.print(
            f"Category renamed to '{category.name}'.",
            style="green",
            markup=False,
        )


@categories_app.command("remove")
def remove_category(
    ctx: typer.Context,
    name: str,
) -> None:
    """Remove a category and its saved connections."""

    with command_scope(ctx) as db_path:
        confirmed_aliases: tuple[str, ...] | None = None

        while True:
            try:
                deleted_count = category_service.delete_category(
                    name,
                    confirmed_aliases=confirmed_aliases,
                    db_path=db_path,
                )

                console.print(
                    f"Category '{name}' removed. "
                    f"{deleted_count} connection(s) deleted.",
                    style="green",
                    markup=False,
                )

                return

            except CategoryDeletionRequiresConfirmation as error:
                console.print(
                    str(error),
                    style="yellow",
                    markup=False,
                )

                for alias in error.aliases:
                    console.print(
                        f"  - {alias}",
                        markup=False,
                    )

                confirmed = typer.confirm(
                    "Are you sure?",
                    default=False,
                )

                if not confirmed:
                    console.print("Operation cancelled.")
                    return

                confirmed_aliases = error.aliases


@app.command("connect")
def connect_to_server(
    ctx: typer.Context,
    alias: str,
) -> None:
    """Connect to a saved SSH server."""

    with command_scope(ctx) as db_path:
        details = connection_service.get_saved_connection(
            alias,
            db_path=db_path,
        )

        connection = details.connection

        console.print(
            f"Connecting to '{connection.alias}' "
            f"({connection.username}@{connection.hostname}:"
            f"{connection.port})...",
            style="cyan",
            markup=False,
        )

        exit_code = run_ssh(connection)

        if exit_code != 0:
            raise typer.Exit(code=exit_code)
