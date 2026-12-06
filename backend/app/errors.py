class DomainError(Exception):
    """Business rule violation, translated to an HTTP response in app.main."""

    status_code = 400

    def __init__(self, detail: str, headers: dict[str, str] | None = None) -> None:
        super().__init__(detail)
        self.detail = detail
        self.headers = headers


class NotFoundError(DomainError):
    status_code = 404


class ConflictError(DomainError):
    status_code = 409


class RuleViolationError(DomainError):
    status_code = 422


class TooManyRequestsError(DomainError):
    status_code = 429
