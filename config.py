"""Configuration management using Pydantic Settings."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Cache
    cache_ttl: int = 300

    # HTTP
    request_timeout: float = 10.0
    max_retries: int = 3
    retry_base_delay: float = 1.0

    # Rate limiting
    rate_limit_per_minute: int = 30

    # Upstash Redis
    upstash_redis_rest_url: str | None = None
    upstash_redis_rest_token: str | None = None

    # Logging
    log_level: str = "INFO"
    log_format: str = "json"  # json or text

    # App
    app_name: str = "Contest Calendar"
    app_version: str = "1.0.0"


settings = Settings()
