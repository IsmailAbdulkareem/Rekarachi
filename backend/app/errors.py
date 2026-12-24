class ApiError(Exception):
    """Rendered by main.py as {code, message, field?}."""

    def __init__(self, status: int, code: str, message: str, field: str | None = None):
        self.status, self.code, self.message, self.field = status, code, message, field


def not_found() -> ApiError:
    return ApiError(404, "not_found", "Not found.")


def stale() -> ApiError:
    return ApiError(409, "conflict", "This record changed. Refresh and try again.")
