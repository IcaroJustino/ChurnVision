"""
Service layer for analytical/aggregated queries.
Mirrors the KPI calculations from the Jupyter notebooks
(churn rates, contract distribution, tenure cohorts, revenue metrics).
"""

import logging
from decimal import Decimal
from typing import Any

import asyncpg

from app.cache import cache, TTLCache
from app.database import get_connection
from app.exceptions import DatabaseConnectionException

logger = logging.getLogger(__name__)


async def get_churn_summary(
    contract: str | None = None,
    internet_service: str | None = None,
) -> dict[str, Any]:
    """
    Computes overall churn rate statistics.
    Optional filters narrow the scope to a specific contract
    or internet service type.
    """
    cache_params = {"contract": contract, "internet_service": internet_service}
    cache_key = TTLCache._make_key("churn_summary", cache_params)

    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    conditions: list[str] = []
    params: list[Any] = []
    idx = 1

    if contract is not None:
        conditions.append(f"contract = ${idx}")
        params.append(contract)
        idx += 1
    if internet_service is not None:
        conditions.append(f"internet_service = ${idx}")
        params.append(internet_service)
        idx += 1

    where = ("WHERE " + " AND ".join(conditions)) if conditions else ""

    query = f"""
        SELECT
            COUNT(*) AS total_customers,
            COUNT(*) FILTER (WHERE churn = 'Yes') AS churned_customers,
            COUNT(*) FILTER (WHERE churn = 'No') AS retained_customers
        FROM customers
        {where}
    """

    try:
        async with get_connection() as conn:
            row = await conn.fetchrow(query, *params)
    except (asyncpg.PostgresError, OSError) as exc:
        logger.error("Database error in get_churn_summary: %s", exc)
        raise DatabaseConnectionException() from exc

    total = row["total_customers"]
    churned = row["churned_customers"]
    retained = row["retained_customers"]

    result = {
        "total_customers": total,
        "churned_customers": churned,
        "retained_customers": retained,
        "churn_rate_percent": round((churned / total) * 100, 2) if total > 0 else 0.0,
    }

    cache.set(cache_key, result)
    return result


async def get_contract_distribution() -> list[dict[str, Any]]:
    """
    Returns churn breakdown grouped by contract type.
    Mirrors the analysis from riskFactorsAnalysis.ipynb.
    """
    cache_key = TTLCache._make_key("contract_distribution", {})

    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    query = """
        SELECT
            contract,
            COUNT(*) AS total,
            COUNT(*) FILTER (WHERE churn = 'Yes') AS churned
        FROM customers
        GROUP BY contract
        ORDER BY total DESC
    """

    try:
        async with get_connection() as conn:
            rows = await conn.fetch(query)
    except (asyncpg.PostgresError, OSError) as exc:
        logger.error("Database error in get_contract_distribution: %s", exc)
        raise DatabaseConnectionException() from exc

    result = [
        {
            "contract": row["contract"],
            "total": row["total"],
            "churned": row["churned"],
            "churn_rate_percent": round(
                (row["churned"] / row["total"]) * 100, 2
            ) if row["total"] > 0 else 0.0,
        }
        for row in rows
    ]

    cache.set(cache_key, result)
    return result


async def get_tenure_distribution() -> list[dict[str, Any]]:
    """
    Returns churn breakdown grouped by tenure ranges (months).
    Cohort boundaries inspired by the exploratoryDataAnalysis.ipynb
    histogram binning approach.
    """
    cache_key = TTLCache._make_key("tenure_distribution", {})

    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    query = """
        SELECT
            CASE
                WHEN tenure BETWEEN 0 AND 6 THEN '0-6 months'
                WHEN tenure BETWEEN 7 AND 12 THEN '7-12 months'
                WHEN tenure BETWEEN 13 AND 24 THEN '13-24 months'
                WHEN tenure BETWEEN 25 AND 48 THEN '25-48 months'
                WHEN tenure BETWEEN 49 AND 60 THEN '49-60 months'
                ELSE '61+ months'
            END AS tenure_range,
            COUNT(*) AS total,
            COUNT(*) FILTER (WHERE churn = 'Yes') AS churned
        FROM customers
        GROUP BY tenure_range
        ORDER BY MIN(tenure)
    """

    try:
        async with get_connection() as conn:
            rows = await conn.fetch(query)
    except (asyncpg.PostgresError, OSError) as exc:
        logger.error("Database error in get_tenure_distribution: %s", exc)
        raise DatabaseConnectionException() from exc

    result = [
        {
            "tenure_range": row["tenure_range"],
            "total": row["total"],
            "churned": row["churned"],
            "churn_rate_percent": round(
                (row["churned"] / row["total"]) * 100, 2
            ) if row["total"] > 0 else 0.0,
        }
        for row in rows
    ]

    cache.set(cache_key, result)
    return result


async def get_revenue_metrics() -> dict[str, Any]:
    """
    Computes revenue summaries segmented by churn status.
    Inspired by the businessMetrics.ipynb CLV/MRR calculations.
    """
    cache_key = TTLCache._make_key("revenue_metrics", {})

    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    query = """
        SELECT
            COALESCE(SUM(monthly_charges), 0) AS total_monthly_revenue,
            COALESCE(SUM(monthly_charges) FILTER (WHERE churn = 'Yes'), 0) AS churned_monthly_revenue,
            COALESCE(SUM(monthly_charges) FILTER (WHERE churn = 'No'), 0) AS retained_monthly_revenue
        FROM customers
    """

    try:
        async with get_connection() as conn:
            row = await conn.fetchrow(query)
    except (asyncpg.PostgresError, OSError) as exc:
        logger.error("Database error in get_revenue_metrics: %s", exc)
        raise DatabaseConnectionException() from exc

    total = row["total_monthly_revenue"]
    churned = row["churned_monthly_revenue"]
    retained = row["retained_monthly_revenue"]

    result = {
        "total_monthly_revenue": total,
        "churned_monthly_revenue": churned,
        "retained_monthly_revenue": retained,
        "revenue_at_risk_percent": round(
            (float(churned) / float(total)) * 100, 2
        ) if total > 0 else 0.0,
    }

    cache.set(cache_key, result)
    return result


async def get_analytics_overview(
    contract: str | None = None,
    internet_service: str | None = None,
) -> dict[str, Any]:
    """
    Aggregates all analytics into a single response payload.
    Designed to power the Angular dashboard with a single API call.
    """
    churn_summary = await get_churn_summary(
        contract=contract, internet_service=internet_service
    )
    contract_dist = await get_contract_distribution()
    tenure_dist = await get_tenure_distribution()
    revenue = await get_revenue_metrics()

    return {
        "churn_summary": churn_summary,
        "contract_distribution": contract_dist,
        "tenure_distribution": tenure_dist,
        "revenue_metrics": revenue,
    }
