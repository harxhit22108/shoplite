from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """
    ShopLite API runtime configuration.
    Per strict requirement: Configured ONLY through environment variables.
    No hardcoded secrets or environment file bakes into images.
    """
    database_url: str = Field(
        ...,
        alias="DATABASE_URL",
        description="PostgreSQL connection string (e.g. postgresql://user:pass@db:5432/shoplite)"
    )
    redis_url: str = Field(
        ...,
        alias="REDIS_URL",
        description="Redis connection string (e.g. redis://redis:6379/0)"
    )
    api_port: int = Field(
        8000,
        alias="API_PORT",
        description="Port for uvicorn server"
    )
    cache_ttl_seconds: int = Field(
        60,
        alias="CACHE_TTL_SECONDS",
        description="TTL for cached product responses in Redis"
    )

    class Config:
        populate_by_name = True
        extra = "ignore"


settings = Settings()
