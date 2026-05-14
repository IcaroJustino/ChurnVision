"""
Unit tests for custom exception classes and handler behavior.
"""

import pytest
from fastapi import status

from app.exceptions import (
    ChurnVisionException,
    CustomerNotFoundException,
    DatabaseConnectionException,
    InvalidFilterParameterException,
)


class TestCustomExceptions:
    """Validates exception hierarchy and message formatting."""

    def test_base_exception_default_status(self):
        exc = ChurnVisionException("Something went wrong")
        assert exc.status_code == 500
        assert exc.message == "Something went wrong"

    def test_customer_not_found_formats_id(self):
        exc = CustomerNotFoundException("CUST-001")
        assert "CUST-001" in exc.message
        assert exc.status_code == status.HTTP_404_NOT_FOUND

    def test_invalid_filter_parameter_with_allowed_values(self):
        exc = InvalidFilterParameterException(
            parameter="contract",
            value="Invalid",
            allowed=["Month-to-month", "One year", "Two year"],
        )
        assert "contract" in exc.message
        assert "Invalid" in exc.message
        assert "Month-to-month" in exc.message
        assert exc.status_code == status.HTTP_400_BAD_REQUEST

    def test_invalid_filter_parameter_without_allowed_values(self):
        exc = InvalidFilterParameterException(
            parameter="gender", value="Unknown"
        )
        assert "gender" in exc.message
        assert "Allowed values" not in exc.message

    def test_database_connection_exception(self):
        exc = DatabaseConnectionException()
        assert exc.status_code == status.HTTP_503_SERVICE_UNAVAILABLE
        assert "database" in exc.message.lower()

    def test_exception_is_subclass_of_base(self):
        assert issubclass(CustomerNotFoundException, ChurnVisionException)
        assert issubclass(InvalidFilterParameterException, ChurnVisionException)
        assert issubclass(DatabaseConnectionException, ChurnVisionException)
