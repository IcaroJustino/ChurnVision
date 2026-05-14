"""
Service layer for customer data retrieval.
Encapsulates all database queries and cache interactions,
keeping route handlers thin and focused on HTTP concerns.
"""

import logging
import math
from decimal import Decimal
from typing import Any

import asyncpg

from app.cache import cache, TTLCache
from app.database import get_connection
from app.exceptions import CustomerNotFoundException, DatabaseConnectionException

logger = logging.getLogger(__name__)

# Column name mapping from DB snake_case to match the Pydantic model fields
_COLUMN_MAP = {
    "customer_id": "customer_id",
    "gender": "gender",
    "senior_citizen": "senior_citizen",
    "partner": "partner",
    "dependents": "dependents",
    "tenure": "tenure",
    "phone_service": "phone_service",
    "multiple_lines": "multiple_lines",
    "internet_service": "internet_service",
    "online_security": "online_security",
    "online_backup": "online_backup",
    "device_protection": "device_protection",
    "tech_support": "tech_support",
    "streaming_tv": "streaming_tv",
    "streaming_movies": "streaming_movies",
    "contract": "contract",
    "paperless_billing": "paperless_billing",
    "payment_method": "payment_method",
    "monthly_charges": "monthly_charges",
    "total_charges": "total_charges",
    "churn": "churn",
}


def _record_to_dict(record: asyncpg.Record) -> dict[str, Any]:
    """Converts an asyncpg Record to a dict with proper Decimal handling."""
    result = {}
    for db_col, model_field in _COLUMN_MAP.items():
        value = record.get(db_col)
        if isinstance(value, Decimal):
            result[model_field] = value
        else:
            result[model_field] = value
    return result


async def get_customers_paginated(
    page: int = 1,
    page_size: int = 20,
    gender: str | None = None,
    senior_citizen: int | None = None,
    partner: str | None = None,
    dependents: str | None = None,
    tenure_min: int | None = None,
    tenure_max: int | None = None,
    internet_service: str | None = None,
    contract: str | None = None,
    churn: str | None = None,
    payment_method: str | None = None,
    monthly_charges_min: float | None = None,
    monthly_charges_max: float | None = None,
    sort_by: str = "customer_id",
    sort_order: str = "asc",
) -> dict[str, Any]:
    """
    Retrieves a paginated, filtered, and sorted list of customers.

    Args:
        page: 1-indexed page number.
        page_size: Number of records per page (max 100).
        gender..payment_method: Optional filter parameters.
        tenure_min/tenure_max: Filter by tenure range (months).
        monthly_charges_min/monthly_charges_max: Filter by monthly charge range.
        sort_by: Column to sort by.
        sort_order: 'asc' or 'desc'.

    Returns:
        Dict with 'data' (list of customer dicts) and 'pagination' metadata.
    """
    # Build cache key from all parameters
    cache_params = {
        "page": page, "page_size": page_size, "gender": gender,
        "senior_citizen": senior_citizen, "partner": partner,
        "dependents": dependents, "tenure_min": tenure_min,
        "tenure_max": tenure_max, "internet_service": internet_service,
        "contract": contract, "churn": churn, "payment_method": payment_method,
        "monthly_charges_min": monthly_charges_min,
        "monthly_charges_max": monthly_charges_max,
        "sort_by": sort_by, "sort_order": sort_order,
    }
    cache_key = TTLCache._make_key("customers_list", cache_params)

    cached_result = cache.get(cache_key)
    if cached_result is not None:
        logger.debug("Cache hit for customers list query")
        return cached_result

    # Validate sort column against allowed columns to prevent SQL injection
    allowed_sort_columns = set(_COLUMN_MAP.keys())
    if sort_by not in allowed_sort_columns:
        sort_by = "customer_id"
    if sort_order.lower() not in ("asc", "desc"):
        sort_order = "asc"

    # Build dynamic WHERE clause with parameterized queries
    conditions: list[str] = []
    params: list[Any] = []
    param_idx = 1

    def _add_filter(column: str, value: Any) -> None:
        nonlocal param_idx
        conditions.append(f"{column} = ${param_idx}")
        params.append(value)
        param_idx += 1

    if gender is not None:
        _add_filter("gender", gender)
    if senior_citizen is not None:
        _add_filter("senior_citizen", senior_citizen)
    if partner is not None:
        _add_filter("partner", partner)
    if dependents is not None:
        _add_filter("dependents", dependents)
    if internet_service is not None:
        _add_filter("internet_service", internet_service)
    if contract is not None:
        _add_filter("contract", contract)
    if churn is not None:
        _add_filter("churn", churn)
    if payment_method is not None:
        _add_filter("payment_method", payment_method)

    if tenure_min is not None:
        conditions.append(f"tenure >= ${param_idx}")
        params.append(tenure_min)
        param_idx += 1
    if tenure_max is not None:
        conditions.append(f"tenure <= ${param_idx}")
        params.append(tenure_max)
        param_idx += 1

    if monthly_charges_min is not None:
        conditions.append(f"monthly_charges >= ${param_idx}")
        params.append(Decimal(str(monthly_charges_min)))
        param_idx += 1
    if monthly_charges_max is not None:
        conditions.append(f"monthly_charges <= ${param_idx}")
        params.append(Decimal(str(monthly_charges_max)))
        param_idx += 1

    where_clause = ""
    if conditions:
        where_clause = "WHERE " + " AND ".join(conditions)

    try:
        async with get_connection() as conn:
            # Count total matching records for pagination metadata
            count_query = f"SELECT COUNT(*) FROM customers {where_clause}"
            total_records = await conn.fetchval(count_query, *params)

            # Fetch the page of data
            offset = (page - 1) * page_size
            data_query = (
                f"SELECT * FROM customers {where_clause} "
                f"ORDER BY {sort_by} {sort_order} "
                f"LIMIT ${param_idx} OFFSET ${param_idx + 1}"
            )
            params.extend([page_size, offset])

            rows = await conn.fetch(data_query, *params)

    except (asyncpg.PostgresError, OSError) as exc:
        logger.error("Database error in get_customers_paginated: %s", exc)
        raise DatabaseConnectionException() from exc

    total_pages = math.ceil(total_records / page_size) if total_records > 0 else 0

    result = {
        "data": [_record_to_dict(row) for row in rows],
        "pagination": {
            "page": page,
            "page_size": page_size,
            "total_records": total_records,
            "total_pages": total_pages,
        },
    }

    cache.set(cache_key, result)
    return result


async def get_customer_by_id(customer_id: str) -> dict[str, Any]:
    """
    Retrieves a single customer by their unique ID.
    Raises CustomerNotFoundException if the record does not exist.
    """
    cache_key = TTLCache._make_key("customer_detail", {"id": customer_id})

    cached_result = cache.get(cache_key)
    if cached_result is not None:
        return cached_result

    try:
        async with get_connection() as conn:
            row = await conn.fetchrow(
                "SELECT * FROM customers WHERE customer_id = $1",
                customer_id,
            )
    except (asyncpg.PostgresError, OSError) as exc:
        logger.error("Database error in get_customer_by_id: %s", exc)
        raise DatabaseConnectionException() from exc

    if row is None:
        raise CustomerNotFoundException(customer_id)

    result = _record_to_dict(row)
    cache.set(cache_key, result)
    return result
