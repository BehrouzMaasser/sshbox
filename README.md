# SSHBox
[![CI](https://github.com/BehrouzMaasser/sshbox/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/BehrouzMaasser/sshbox/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.12%2B-blue)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A lightweight, cross-platform command-line application for organizing, managing, and connecting to saved SSH servers.

SSHBox eliminates the need to remember server addresses, usernames, ports, and SSH identity file paths by providing a simple alias-based interface.

## Features

- Save SSH connection profiles using unique aliases.
- Organize connections into categories.
- Case-insensitive aliases and category names.
- List, filter, inspect, update, and remove saved connections.
- Automatically create missing categories.
- Confirm cascading deletion of categories and their associated connections.
- Establish interactive SSH sessions through OpenSSH.
- Configure the local database location.
- Store connection metadata locally using SQLite.

## Requirements

- Python 3.12 or newer
- OpenSSH client available on PATH

## Installation

Using uv:

```bash
uv tool install git+https://github.com/BehrouzMaasser/sshbox.git
```

Alternatively, using pipx:

```bash
pipx install git+https://github.com/BehrouzMaasser/sshbox.git
```

Installation directly from GitHub also requires Git.

## Quick Start

Save a connection:

```bash
sshbox add production -H example.com -u deploy -c Work
```

List saved connections:

```bash
sshbox list
```

Filter by category:

```bash
sshbox list --category work
```

Inspect a connection:

```bash
sshbox show production
```

Update a connection:

```bash
sshbox edit production --port 2222
```

Connect to a server:

```bash
sshbox connect production
```

Remove a connection:

```bash
sshbox remove production
```

## Category Management

```bash
sshbox categories add Personal
sshbox categories list
sshbox categories rename personal private
sshbox categories remove private
```

Removing a nonempty category requires confirmation before deleting its associated saved connection profiles.

## Configuration

SSHBox stores its database in the platform-specific user data directory.

Override the default database location using:

```bash
sshbox --db-path ./servers.db list
```

Alternatively, set the `SSHBOX_DB_PATH` environment variable.

Configuration precedence:

1. Command-line option
2. Environment variable
3. Platform-specific default

## Architecture

SSHBox follows a layered architecture that separates presentation, business logic, persistence, and external process execution.

```text
CLI (Typer + Rich)
        |
   Service Layer
        |
 Repository Layer
        |
      SQLite

CLI --> SSH Execution Module --> OpenSSH
```

- **CLI:** Command parsing, presentation, confirmation prompts, and error reporting.
- **Services:** Validation, normalization, business rules, and transaction orchestration.
- **Repositories:** Parameterized SQL queries and database record mapping.
- **Database:** Connection management, commits, rollbacks, and schema initialization.
- **SSH module:** Safe argument construction and interactive subprocess execution.

## Security

SSHBox stores connection metadata and optional identity file paths. It does not store SSH passwords or private key contents.

SSH authentication and server host verification are delegated to OpenSSH. Commands are executed without local shell interpretation.

## Development

Clone the repository:

```bash
git clone https://github.com/BehrouzMaasser/sshbox.git
cd sshbox
```

Install project dependencies:

```bash
uv sync
```

Run the application:

```bash
uv run sshbox --help
```

Run tests:

```bash
uv run pytest
```

Generate a coverage report:

```bash
uv run pytest --cov=sshbox --cov-report=term-missing
```

Check code quality:

```bash
uv run ruff check .
uv run ruff format --check .
```

Automated tests use isolated SQLite databases and simulated SSH process execution without requiring access to a real server.

## Technology Stack

Python, Typer, Rich, SQLite, Platformdirs, OpenSSH, uv, pytest, and Ruff.

## License

MIT License.
