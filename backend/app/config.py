"""
Application configuration loaded from environment variables.
Uses pydantic-settings for validated, type-safe configuration management.
"""

from functools import lru_cache

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """
    Centralized application settings.
    All values are read from environment variables or a .env file.
    """

    # --- Application ---
    app_name: str = "ChurnVision API"
    app_version: str = "1.0.0"
    debug: bool = False

    # --- Database ---
    database_url: str = "postgresql://root:rootpassword@db:5432/churnvision"

    # --- Security ---
    api_key: str = "changeme-generate-a-secure-key"

    # --- Rate Limiting ---
    rate_limit_requests: int = 100
    rate_limit_window_seconds: int = 60

    # --- Cache ---
    cache_ttl_seconds: int = 300
    cache_max_size: int = 512

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": False,
    }


@lru_cache()
def get_settings() -> Settings:
    """
    Returns a cached singleton of the application settings.
    The lru_cache ensures the .env file is read only once per process lifecycle.
    """
    return Settings()
