import subprocess
from dataclasses import replace
from pathlib import Path

import pytest

from sshbox import ssh
from sshbox.exceptions import (
    SSHExecutionError,
    ValidationError,
)
from sshbox.models import SSHConnection


@pytest.fixture
def connection():
    return SSHConnection(
        id=1,
        alias="my-vps",
        hostname="203.0.113.10",
        username="root",
        port=2222,
        category_id=1,
        identity_file=None,
        created_at="2026-11-28 12:00:00",
    )


def test_build_ssh_command(connection):
    command = ssh.build_ssh_command(connection)

    assert command == [
        "ssh",
        "-p",
        "2222",
        "-l",
        "root",
        "--",
        "203.0.113.10",
    ]


def test_build_command_with_identity_file(connection):
    connection = replace(
        connection,
        identity_file="~/.ssh/MyKey",
    )

    command = ssh.build_ssh_command(connection)

    expected_path = str(Path("~/.ssh/MyKey").expanduser())

    assert command == [
        "ssh",
        "-p",
        "2222",
        "-l",
        "root",
        "-i",
        expected_path,
        "--",
        "203.0.113.10",
    ]


def test_reject_invalid_hostname(connection):
    connection = replace(
        connection,
        hostname="-invalid",
    )

    with pytest.raises(ValidationError):
        ssh.build_ssh_command(connection)


def test_reject_relative_identity_file(connection):
    connection = replace(
        connection,
        identity_file="keys/my-key",
    )

    with pytest.raises(ValidationError):
        ssh.build_ssh_command(connection)


@pytest.mark.parametrize(
    "returncode, expected",
    [
        (0, 0),
        (7, 7),
        (255, 255),
        (-2, 130),
        (-15, 143),
    ],
)
def test_run_ssh_exit_codes(
    connection,
    monkeypatch,
    returncode,
    expected,
):
    def fake_run(command, *, shell, check):
        assert shell is False
        assert check is False

        assert command == [
            "ssh",
            "-p",
            "2222",
            "-l",
            "root",
            "--",
            "203.0.113.10",
        ]

        return subprocess.CompletedProcess(
            args=command,
            returncode=returncode,
        )

    monkeypatch.setattr(
        ssh.subprocess,
        "run",
        fake_run,
    )

    assert ssh.run_ssh(connection) == expected


def test_ssh_executable_missing(
    connection,
    monkeypatch,
):
    def fake_run(*args, **kwargs):
        raise FileNotFoundError("ssh")

    monkeypatch.setattr(
        ssh.subprocess,
        "run",
        fake_run,
    )

    with pytest.raises(SSHExecutionError) as exc_info:
        ssh.run_ssh(connection)

    assert isinstance(
        exc_info.value.__cause__,
        FileNotFoundError,
    )


def test_ssh_keyboard_interrupt(
    connection,
    monkeypatch,
):
    def fake_run(*args, **kwargs):
        raise KeyboardInterrupt

    monkeypatch.setattr(
        ssh.subprocess,
        "run",
        fake_run,
    )

    assert ssh.run_ssh(connection) == 130
