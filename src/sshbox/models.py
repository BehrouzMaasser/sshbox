from dataclasses import dataclass


@dataclass(frozen=True)
class Category:
    id: int
    name: str


@dataclass(frozen=True)
class SSHConnection:
    id: int
    alias: str
    hostname: str
    username: str
    port: int
    category_id: int
    identity_file: str | None
    created_at: str


@dataclass(frozen=True)
class ConnectionDetails:
    connection: SSHConnection
    category_name: str
