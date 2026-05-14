"""
Custom exception classes and global exception handlers for FastAPI.
Maps expected operational errors to structured, user-safe JSON responses
while logging full technical details for debugging.
"""

import logging
import traceback

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Custom Exception Classes
# ---------------------------------------------------------------------------

class ChurnVisionException(Exception):
    """Base exception for all application-specific errors."""

    def __init__(self, message: str, status_code: int = 500):
        self.message = message
        self.status_code = status_code
        super().__init__(self.message)


class CustomerNotFoundException(ChurnVisionException):
    """Raised when a customer record is not found in the database."""

    def __init__(self, customer_id: str):
        super().__init__(
            message=f"Customer with ID '{customer_id}' was not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )


class InvalidFilterParameterException(ChurnVisionException):
    """Raised when a query filter contains invalid or unsupported values."""

    def __init__(self, parameter: str, value: str, allowed: list[str] | None = None):
        allowed_msg = f" Allowed values: {allowed}" if allowed else ""
        super().__init__(
            message=(
                f"Invalid value '{value}' for filter parameter '{parameter}'.{allowed_msg}"
            ),
            status_code=status.HTTP_400_BAD_REQUEST,
        )


class DatabaseConnectionException(ChurnVisionException):
    """Raised when the database is unreachable or a query fails unexpectedly."""

    def __init__(self):
        super().__init__(
            message="A database error occurred. Please try again later.",
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        )


# ---------------------------------------------------------------------------
# Global Exception Handlers
# ---------------------------------------------------------------------------

def _build_error_response(
    status_code: int,
    message: str,
    error_type: str,
) -> JSONResponse:
    """Builds a consistent error JSON response envelope."""
    return JSONResponse(
        status_code=status_code,
        content={
            "success": False,
            "error": {
                "type": error_type,
                "message": message,
                "status_code": status_code,
            },
        },
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Registers all custom exception handlers onto the FastAPI app instance."""

    @app.exception_handler(ChurnVisionException)
    async def churnvision_exception_handler(
        _request: Request, exc: ChurnVisionException
    ) -> JSONResponse:
        logger.warning(
            "Application error [%d]: %s", exc.status_code, exc.message
        )
        return _build_error_response(
            status_code=exc.status_code,
            message=exc.message,
            error_type=type(exc).__name__,
        )

    @app.exception_handler(404)
    async def not_found_handler(
        _request: Request, _exc: Exception
    ) -> JSONResponse:
        return _build_error_response(
            status_code=status.HTTP_404_NOT_FOUND,
            message="The requested resource was not found.",
            error_type="NotFoundError",
        )

    @app.exception_handler(500)
    async def internal_server_error_handler(
        _request: Request, exc: Exception
    ) -> JSONResponse:
        logger.error(
            "Unhandled server error: %s\n%s",
            str(exc),
            traceback.format_exc(),
        )
        return _build_error_response(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            message="An unexpected internal error occurred. Our team has been notified.",
            error_type="InternalServerError",
        )

    @app.exception_handler(422)
    async def validation_error_handler(
        _request: Request, exc: Exception
    ) -> JSONResponse:
        logger.info("Validation error: %s", str(exc))
        return _build_error_response(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            message="Request validation failed. Please check your input parameters.",
            error_type="ValidationError",
        )
