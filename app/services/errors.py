"""Shared domain errors. Routers translate these into HTTP responses."""


class ServiceError(Exception):
    """Business-logic failure that should surface as a 4xx response."""

    def __init__(self, message: str, code: str = "service_error", status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code


class AuthError(ServiceError):
    def __init__(self, message: str, code: str = "auth_error", status_code: int = 401):
        super().__init__(message, code, status_code)


class NotFoundError(ServiceError):
    def __init__(self, message: str = "Not found"):
        super().__init__(message, "not_found", 404)


class ForbiddenError(ServiceError):
    def __init__(self, message: str = "You don't have permission to do that."):
        super().__init__(message, "forbidden", 403)
