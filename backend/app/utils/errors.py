"""
Custom exception classes for the application.
Provides structured error handling across routes and services.
"""


class ApplicationError(Exception):
    """Base exception class for application errors"""
    def __init__(self, message, status_code=500, error_code=None):
        self.message = message
        self.status_code = status_code
        self.error_code = error_code or "INTERNAL_ERROR"
        super().__init__(self.message)

    def to_dict(self):
        """Convert exception to API response format"""
        return {
            "error": self.error_code,
            "message": self.message
        }


class ValidationError(ApplicationError):
    """Raised when input validation fails"""
    def __init__(self, message, field=None):
        super().__init__(message, status_code=400, error_code="VALIDATION_ERROR")
        self.field = field


class AuthenticationError(ApplicationError):
    """Raised when authentication fails"""
    def __init__(self, message="Invalid credentials"):
        super().__init__(message, status_code=401, error_code="AUTHENTICATION_ERROR")


class AuthorizationError(ApplicationError):
    """Raised when user lacks permission"""
    def __init__(self, message="Access denied"):
        super().__init__(message, status_code=403, error_code="AUTHORIZATION_ERROR")


class NotFoundError(ApplicationError):
    """Raised when resource not found"""
    def __init__(self, message="Resource not found"):
        super().__init__(message, status_code=404, error_code="NOT_FOUND")


class DuplicateError(ApplicationError):
    """Raised when trying to create duplicate resource"""
    def __init__(self, message="Resource already exists"):
        super().__init__(message, status_code=409, error_code="DUPLICATE_ERROR")


class SessionError(ApplicationError):
    """Raised when session operations fail"""
    def __init__(self, message="Session error"):
        super().__init__(message, status_code=401, error_code="SESSION_ERROR")
