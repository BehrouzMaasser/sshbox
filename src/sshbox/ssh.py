import subprocess
from pathlib import Path

from sshbox.exceptions import (
    SSHExecutionError,
    ValidationError,
)
from sshbox.models import SSHConnection
from sshbox.validation import (
    normalize_hostname,
    normalize_username,
    validate_identity_file,
    validate_port,
)


def build_ssh_command(
    connection: SSHConnection,
) -> list[str]:

    hostname = normalize_hostname(connection.hostname)
    username = normalize_username(connection.username)
    port = validate_port(connection.port)

    identity_file = validate_identity_file(connection.identity_file)

    command = [
        "ssh",
        "-p",
        str(port),
        "-l",
        username,
    ]

    if identity_file is not None:
        try:
            path = Path(identity_file).expanduser()
        except RuntimeError as error:
            raise ValidationError("Cannot expand identity file path.") from error

        if not path.is_absolute():
            raise ValidationError(
                "Identity file must use an absolute path or a path starting with ~/."
            )

        command.extend(["-i", str(path)])

    command.extend(["--", hostname])

    return command


def run_ssh(connection: SSHConnection) -> int:

    command = build_ssh_command(connection)

    try:
        result = subprocess.run(
            command,
            shell=False,
            check=False,
        )

    except FileNotFoundError as error:
        raise SSHExecutionError(
            "OpenSSH client was not found. "
            "Make sure ssh is installed and available on PATH."
        ) from error

    except OSError as error:
        raise SSHExecutionError(f"Could not launch SSH: {error}") from error

    except KeyboardInterrupt:
        return 130

    if result.returncode < 0:
        return 128 + abs(result.returncode)

    return result.returncode
