"""
ChurnVision API — Entry Point

FastAPI application with:
- Async PostgreSQL connection pooling (asyncpg)
- API key authentication via X-API-Key header
- Per-IP sliding window rate limiting
- In-memory TTL cache for query performance
- Structured exception handling with custom error types
- Swagger/ReDoc documentation at /docs and /redoc
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import close_pool, create_pool, set_pool
from app.exceptions import register_exception_handlers
from app.routers import analytics, customers

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Manages the application lifecycle.
    Creates the database pool on startup and closes it on shutdown.
    """
    logger.info("Starting %s v%s", settings.app_name, settings.app_version)
    pool = await create_pool()
    await set_pool(pool)
    logger.info("Application startup complete.")
    yield
    await close_pool()
    logger.info("Application shutdown complete.")


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "REST API for the ChurnVision customer retention analytics platform. "
        "Provides paginated customer data, filterable queries, and aggregated "
        "churn metrics derived from the Telco Customer Churn dataset."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

# --- CORS Configuration ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict in production to the Angular frontend origin
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Exception Handlers ---
register_exception_handlers(app)

# --- Routers ---
app.include_router(customers.router)
app.include_router(analytics.router)


# --- Health & Root Endpoints (no auth required) ---

@app.get("/", tags=["Health"])
def read_root():
    """Root endpoint confirming the API is running."""
    return {"message": f"Welcome to {settings.app_name}"}


@app.get("/api/health", tags=["Health"])
def health_check():
    """Health check endpoint for container orchestration probes."""
    return {
        "status": "healthy",
        "version": settings.app_version,
    }
