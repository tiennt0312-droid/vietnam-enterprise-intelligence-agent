class AppError(Exception):
    """Base application exception with a safe client-facing message."""


class NotFoundError(AppError):
    pass


class ExternalSourceError(AppError):
    pass


class AIServiceError(AppError):
    pass

