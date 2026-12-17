import pytest

from sshbox.exceptions import ValidationError
from sshbox.validation import (
    normalize_alias,
    normalize_hostname,
    normalize_username,
    validate_identity_file,
    validate_port,
)


def test_normalize_alias():
    alias = "  MY-VPS  "

    result = normalize_alias(alias)

    assert result == "my-vps"


def test_invalid_alias():
    with pytest.raises(ValidationError):
        normalize_alias("my server")


def test_username_preserves_case():
    assert normalize_username("Admin") == "Admin"


def test_identity_file_preserves_case():
    path = "~/.ssh/MyPrivateKey"

    assert validate_identity_file(path) == path


def test_normalize_hostname():
    assert normalize_hostname("  EXAMPLE.COM  ") == "example.com"


@pytest.mark.parametrize(
    "port",
    [0, -1, 65536, 99999, True, "22", None],
)
def test_invalid_ports(port):
    with pytest.raises(ValidationError):
        validate_port(port)


@pytest.mark.parametrize(
    "port",
    [1, 22, 2222, 65535],
)
def test_valid_ports(port):
    assert validate_port(port) == port
