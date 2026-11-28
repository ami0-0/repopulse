from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "RepoPulse"
    database_url: str = "postgresql+psycopg2://repopulse:repopulse@db:5432/repopulse"
    github_api_base: str = "https://api.github.com"
    github_token: str | None = None
    github_timeout_seconds: float = 6.0
    cache_ttl_seconds: int = 300
    circuit_breaker_failure_threshold: int = 3
    circuit_breaker_recovery_seconds: int = 30

    class Config:
        env_file = ".env"


settings = Settings()
