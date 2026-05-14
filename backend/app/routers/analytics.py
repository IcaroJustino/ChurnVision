"""
Analytics endpoints providing aggregated metrics and KPIs.
These endpoints power the Angular dashboard with pre-computed
churn statistics, contract distributions, and revenue insights.
"""

from fastapi import APIRouter, Depends, Query

from app.cache import cache
from app.dependencies import enforce_rate_limit, verify_api_key
from app.models.customer import (
    AnalyticsSummaryResponse,
    ChurnSummary,
    ContractDistribution,
    ContractEnum,
    InternetServiceEnum,
    RevenueMetrics,
    TenureDistribution,
)
from app.services import analytics_service

router = APIRouter(
    prefix="/api/analytics",
    tags=["Analytics"],
    dependencies=[Depends(verify_api_key), Depends(enforce_rate_limit)],
)


@router.get(
    "/overview",
    response_model=AnalyticsSummaryResponse,
    summary="Full analytics overview",
    description=(
        "Returns a comprehensive analytics summary including churn rates, "
        "contract distribution, tenure cohort analysis, and revenue metrics. "
        "Designed for powering the executive dashboard in a single call."
    ),
)
async def analytics_overview(
    contract: ContractEnum | None = Query(
        None, description="Filter churn summary by contract type"
    ),
    internet_service: InternetServiceEnum | None = Query(
        None, description="Filter churn summary by internet service"
    ),
) -> AnalyticsSummaryResponse:
    data = await analytics_service.get_analytics_overview(
        contract=contract.value if contract else None,
        internet_service=internet_service.value if internet_service else None,
    )
    return AnalyticsSummaryResponse(**data)


@router.get(
    "/churn-summary",
    response_model=dict,
    summary="Churn rate statistics",
    description="Returns global churn rate with optional contract/service filters.",
)
async def churn_summary(
    contract: ContractEnum | None = Query(None),
    internet_service: InternetServiceEnum | None = Query(None),
) -> dict:
    result = await analytics_service.get_churn_summary(
        contract=contract.value if contract else None,
        internet_service=internet_service.value if internet_service else None,
    )
    return {"success": True, "data": result}


@router.get(
    "/contract-distribution",
    response_model=dict,
    summary="Customer distribution by contract type",
    description="Returns churn breakdown grouped by contract type.",
)
async def contract_distribution() -> dict:
    result = await analytics_service.get_contract_distribution()
    return {"success": True, "data": result}


@router.get(
    "/tenure-distribution",
    response_model=dict,
    summary="Churn by tenure range",
    description="Returns churn analysis segmented by customer tenure cohorts.",
)
async def tenure_distribution() -> dict:
    result = await analytics_service.get_tenure_distribution()
    return {"success": True, "data": result}


@router.get(
    "/revenue-metrics",
    response_model=dict,
    summary="Revenue summary by churn status",
    description="Returns total, churned, and retained monthly revenue with at-risk percentage.",
)
async def revenue_metrics() -> dict:
    result = await analytics_service.get_revenue_metrics()
    return {"success": True, "data": result}


@router.get(
    "/cache-stats",
    response_model=dict,
    summary="Cache performance statistics",
    description="Returns cache hit/miss rates and current size for monitoring.",
)
async def cache_stats() -> dict:
    return {"success": True, "data": cache.stats}
