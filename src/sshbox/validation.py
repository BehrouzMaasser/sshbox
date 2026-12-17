import ipaddress
import re

from sshbox.exceptions import ValidationError


def normalize_alias(alias: str) -> str:
    if not isinstance(alias, str):
        raise ValidationError("Alias must be a string.")

    alias = alias.strip().lower()

    if not re.fullmatch(r"[a-z0-9][a-z0-9_.-]*", alias):
        raise ValidationError(
            "Alias must start with a letter or digit "
            "and contain only letters, digits, dots, "
            "underscores or hyphens."
        )

    return alias


def normalize_hostname(hostname: str) -> str:
    if not isinstance(hostname, str):
        raise ValidationError("Hostname must be a string.")

    hostname = hostname.strip().lower()

    if not hostname or "%" in hostname:
        raise ValidationError("Invalid hostname.")

    try:
        return str(ipaddress.ip_address(hostname))
    except ValueError:
        pass

    # A fully qualified DNS name may end with a dot.
    dns_name = hostname.removesuffix(".")

    if len(dns_name) > 253:
        raise ValidationError("Hostname is too long.")

    labels = dns_name.split(".")

    for label in labels:
        if not re.fullmatch(
            r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?",
            label,
        ):
            raise ValidationError("Invalid hostname.")

    return hostname


def normalize_username(username: str) -> str:
    if not isinstance(username, str):
        raise ValidationError("Username must be a string.")

    username = username.strip()

    if not re.fullmatch(
        r"[a-zA-Z0-9_][a-zA-Z0-9_.-]*",
        username,
    ):
        raise ValidationError("Invalid SSH username.")

    return username


def validate_port(port: int) -> int:
    if type(port) is not int or not 1 <= port <= 65535:
        raise ValidationError("Port must be an integer between 1 and 65535.")

    return port


def validate_identity_file(
    identity_file: str | None,
) -> str | None:

    if identity_file is None:
        return None

    if (
        not isinstance(identity_file, str)
        or not identity_file.strip()
        or "\x00" in identity_file
    ):
        raise ValidationError("Invalid identity file path.")

    return identity_file
