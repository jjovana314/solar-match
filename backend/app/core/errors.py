"""Domain errors raised by services; main.py turns them into HTTP responses."""


class DomainError(Exception):
    status_code = 400

    def __init__(self, detail: str):
        super().__init__(detail)
        self.detail = detail


class NotFoundError(DomainError):
    # Also used when something exists but belongs to someone else, so ids can't be probed.
    status_code = 404


class ConflictError(DomainError):
    """The request is valid but the current state does not allow it (e.g. project is closed)."""

    status_code = 409
