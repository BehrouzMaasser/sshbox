from pathlib import Path

import pytest

from sshbox.database import initialize_database
from sshbox.models import SSHConnection
from sshbox.services import connections as service


@pytest.fixture
def db_path(tmp_path: Path) -> Path:
    path = tmp_path / "test.db"

    initialize_database(path)

    return path


@pytest.fixture
def saved_connection(db_path) -> SSHConnection:
    return service.create_connection(
        alias="my-vps",
        hostname="203.0.113.10",
        username="root",
        category="personal",
        identity_file="~/.ssh/id_ed25519",
        db_path=db_path,
    )
