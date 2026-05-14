"""
Customer data endpoints with pagination, filtering, and sorting.
All routes require a valid X-API-Key header and are rate-limited.
"""

from fastapi import APIRouter, Depends, Query

from app.dependencies import enforce_rate_limit, verify_api_key
from app.models.customer import (
    ContractEnum,
    GenderEnum,
    InternetServiceEnum,
    PaginatedCustomerResponse,
    PaymentMethodEnum,
    SingleCustomerResponse,
    YesNoEnum,
)
from app.services import customer_service

router = APIRouter(
    prefix="/api/customers",
    tags=["Customers"],
    dependencies=[Depends(verify_api_key), Depends(enforce_rate_limit)],
)


@router.get(
    "",
    response_model=PaginatedCustomerResponse,
    summary="List customers with pagination and filters",
    description=(
        "Returns a paginated list of customers. Supports filtering by "
        "gender, senior citizen status, contract type, internet service, "
        "churn status, payment method, tenure range, and monthly charges range. "
        "Results can be sorted by any column."
    ),
)
async def list_customers(
    page: int = Query(1, ge=1, description="Page number (1-indexed)"),
    page_size: int = Query(20, ge=1, le=100, description="Records per page (max 100)"),
    gender: GenderEnum | None = Query(None, description="Filter by gender"),
    senior_citizen: int | None = Query(
        None, ge=0, le=1, description="Filter by senior citizen (0 or 1)"
    ),
    partner: YesNoEnum | None = Query(None, description="Filter by partner status"),
    dependents: YesNoEnum | None = Query(None, description="Filter by dependents"),
    tenure_min: int | None = Query(
        None, ge=0, description="Minimum tenure in months"
    ),
    tenure_max: int | None = Query(
        None, ge=0, description="Maximum tenure in months"
    ),
    internet_service: InternetServiceEnum | None = Query(
        None, description="Filter by internet service type"
    ),
    contract: ContractEnum | None = Query(None, description="Filter by contract type"),
    churn: YesNoEnum | None = Query(None, description="Filter by churn status"),
    payment_method: PaymentMethodEnum | None = Query(
        None, description="Filter by payment method"
    ),
    monthly_charges_min: float | None = Query(
        None, ge=0, description="Minimum monthly charges"
    ),
    monthly_charges_max: float | None = Query(
        None, ge=0, description="Maximum monthly charges"
    ),
    sort_by: str = Query(
        "customer_id",
        description="Column to sort by (e.g., tenure, monthly_charges, churn)",
    ),
    sort_order: str = Query(
        "asc", pattern="^(asc|desc)$", description="Sort direction: asc or desc"
    ),
) -> PaginatedCustomerResponse:
    result = await customer_service.get_customers_paginated(
        page=page,
        page_size=page_size,
        gender=gender.value if gender else None,
        senior_citizen=senior_citizen,
        partner=partner.value if partner else None,
        dependents=dependents.value if dependents else None,
        tenure_min=tenure_min,
        tenure_max=tenure_max,
        internet_service=internet_service.value if internet_service else None,
        contract=contract.value if contract else None,
        churn=churn.value if churn else None,
        payment_method=payment_method.value if payment_method else None,
        monthly_charges_min=monthly_charges_min,
        monthly_charges_max=monthly_charges_max,
        sort_by=sort_by,
        sort_order=sort_order,
    )

    return PaginatedCustomerResponse(
        data=result["data"],
        pagination=result["pagination"],
    )


@router.get(
    "/{customer_id}",
    response_model=SingleCustomerResponse,
    summary="Get a single customer by ID",
    description="Retrieves the full record for a specific customer by their unique ID.",
)
async def get_customer(customer_id: str) -> SingleCustomerResponse:
    customer = await customer_service.get_customer_by_id(customer_id)
    return SingleCustomerResponse(data=customer)
