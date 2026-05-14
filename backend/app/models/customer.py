"""
Pydantic schemas for the Customer domain.
Mirrors the 'customers' table defined in Init.sql.
Separates response models from query filter models to maintain
clear API contracts.
"""

from decimal import Decimal
from enum import Enum

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Enums for validated filter values
# ---------------------------------------------------------------------------

class GenderEnum(str, Enum):
    male = "Male"
    female = "Female"


class YesNoEnum(str, Enum):
    yes = "Yes"
    no = "No"


class InternetServiceEnum(str, Enum):
    dsl = "DSL"
    fiber_optic = "Fiber optic"
    no = "No"


class ContractEnum(str, Enum):
    month_to_month = "Month-to-month"
    one_year = "One year"
    two_year = "Two year"


class PaymentMethodEnum(str, Enum):
    electronic_check = "Electronic check"
    mailed_check = "Mailed check"
    bank_transfer = "Bank transfer (automatic)"
    credit_card = "Credit card (automatic)"


class ServiceOptionEnum(str, Enum):
    """Used for services that can be Yes, No, or 'No internet/phone service'."""
    yes = "Yes"
    no = "No"
    no_internet = "No internet service"
    no_phone = "No phone service"


# ---------------------------------------------------------------------------
# Response Schemas
# ---------------------------------------------------------------------------

class CustomerResponse(BaseModel):
    """Schema for a single customer record returned by the API."""

    customer_id: str = Field(..., description="Unique customer identifier")
    gender: str | None = None
    senior_citizen: int | None = Field(None, description="1 = senior, 0 = not senior")
    partner: str | None = None
    dependents: str | None = None
    tenure: int | None = Field(None, description="Number of months as a customer")
    phone_service: str | None = None
    multiple_lines: str | None = None
    internet_service: str | None = None
    online_security: str | None = None
    online_backup: str | None = None
    device_protection: str | None = None
    tech_support: str | None = None
    streaming_tv: str | None = None
    streaming_movies: str | None = None
    contract: str | None = None
    paperless_billing: str | None = None
    payment_method: str | None = None
    monthly_charges: Decimal | None = None
    total_charges: Decimal | None = None
    churn: str | None = None

    model_config = {"from_attributes": True}


class PaginationMeta(BaseModel):
    """Metadata about the current page of results."""

    page: int = Field(..., description="Current page number (1-indexed)")
    page_size: int = Field(..., description="Number of records per page")
    total_records: int = Field(..., description="Total matching records in the database")
    total_pages: int = Field(..., description="Total number of available pages")


class PaginatedCustomerResponse(BaseModel):
    """Paginated response envelope for customer list queries."""

    success: bool = True
    data: list[CustomerResponse]
    pagination: PaginationMeta


class SingleCustomerResponse(BaseModel):
    """Response envelope for a single customer lookup."""

    success: bool = True
    data: CustomerResponse


# ---------------------------------------------------------------------------
# Analytics Schemas
# ---------------------------------------------------------------------------

class ChurnSummary(BaseModel):
    """Global churn rate statistics."""

    total_customers: int
    churned_customers: int
    retained_customers: int
    churn_rate_percent: float


class ContractDistribution(BaseModel):
    """Customer count grouped by contract type."""

    contract: str
    total: int
    churned: int
    churn_rate_percent: float


class TenureDistribution(BaseModel):
    """Churn breakdown by tenure range (months)."""

    tenure_range: str
    total: int
    churned: int
    churn_rate_percent: float


class RevenueMetrics(BaseModel):
    """Revenue summary segmented by churn status."""

    total_monthly_revenue: Decimal
    churned_monthly_revenue: Decimal
    retained_monthly_revenue: Decimal
    revenue_at_risk_percent: float


class AnalyticsSummaryResponse(BaseModel):
    """Complete analytics overview combining all metric groups."""

    success: bool = True
    churn_summary: ChurnSummary
    contract_distribution: list[ContractDistribution]
    tenure_distribution: list[TenureDistribution]
    revenue_metrics: RevenueMetrics
