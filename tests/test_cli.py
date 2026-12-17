from typer.testing import CliRunner

from sshbox import cli
from sshbox.cli import app
from sshbox.services import connections as service

runner = CliRunner()


def test_cli_help():
    result = runner.invoke(app, ["--help"])

    assert result.exit_code == 0
    assert "connect" in result.output
    assert "categories" in result.output


def test_cli_add_and_show(db_path):
    result = runner.invoke(
        app,
        [
            "--db-path",
            str(db_path),
            "add",
            "my-vps",
            "-H",
            "203.0.113.10",
            "-u",
            "root",
            "-c",
            "Personal",
        ],
    )

    assert result.exit_code == 0
    assert "saved" in result.output

    result = runner.invoke(
        app,
        [
            "--db-path",
            str(db_path),
            "show",
            "my-vps",
        ],
    )

    assert result.exit_code == 0
    assert "203.0.113.10" in result.output


def test_cli_invalid_port(db_path, saved_connection):
    result = runner.invoke(
        app,
        [
            "--db-path",
            str(db_path),
            "edit",
            "my-vps",
            "--port",
            "0",
        ],
    )

    assert result.exit_code == 1
    assert "65535" in result.output


def test_cli_missing_connection(db_path):
    result = runner.invoke(
        app,
        [
            "--db-path",
            str(db_path),
            "show",
            "unknown",
        ],
    )

    assert result.exit_code == 1
    assert "does not exist" in result.output


def test_cli_cancel_category_deletion(
    db_path,
    saved_connection,
):
    result = runner.invoke(
        app,
        [
            "--db-path",
            str(db_path),
            "categories",
            "remove",
            "Personal",
        ],
        input="n\n",
    )

    assert result.exit_code == 0
    assert "cancelled" in result.output.lower()

    assert len(service.list_connections(db_path=db_path)) == 1


def test_cli_confirm_category_deletion(
    db_path,
    saved_connection,
):
    result = runner.invoke(
        app,
        [
            "--db-path",
            str(db_path),
            "categories",
            "remove",
            "Personal",
        ],
        input="y\n",
    )

    assert result.exit_code == 0

    assert service.list_connections(db_path=db_path) == []


def test_cli_connect_exit_code(
    db_path,
    saved_connection,
    monkeypatch,
):
    def fake_run_ssh(connection):
        assert connection.alias == "my-vps"

        return 7

    monkeypatch.setattr(
        cli,
        "run_ssh",
        fake_run_ssh,
    )

    result = runner.invoke(
        app,
        [
            "--db-path",
            str(db_path),
            "connect",
            "my-vps",
        ],
    )

    assert result.exit_code == 7
    assert "Connecting" in result.output
