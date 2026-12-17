class SSHBoxError(Exception):
    """Base exception for SSHBox application errors."""


class ValidationError(SSHBoxError):
    """Invalid application input."""


class CategoryAlreadyExistsError(SSHBoxError):
    """A category with this name already exists."""


class CategoryNotFoundError(SSHBoxError):
    """The requested category does not exist."""


class ProtectedCategoryError(SSHBoxError):
    """An operation on the default category is prohibited."""


class CategoryDeletionRequiresConfirmation(SSHBoxError):
    """Deleting this category requires explicit confirmation."""

    def __init__(
        self,
        name: str,
        aliases: tuple[str, ...],
    ) -> None:
        self.name = name
        self.aliases = aliases

        super().__init__(
            f"Deleting '{name}' will remove {len(aliases)} saved connection(s)."
        )


class ConnectionAlreadyExistsError(SSHBoxError):
    """A connection with this alias already exists."""


class ConnectionNotFoundError(SSHBoxError):
    """The requested connection does not exist."""


class SSHExecutionError(SSHBoxError):
    """The SSH client could not be launched."""
