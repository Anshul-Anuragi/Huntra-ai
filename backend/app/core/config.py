from typing import List
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "Huntra AI API"
    VERSION: str = "0.1.0"
    API_V1_STR: str = "/api"
    
    # Database Settings
    # Default to host-mapped port 5433 for local host runs; can be overridden via DATABASE_URL
    DATABASE_URL: str = Field(
        default="postgresql+asyncpg://opportunity_user:opportunity_password@localhost:5433/opportunity_radar",
        description="Async PostgreSQL connection URL (e.g. postgresql+asyncpg://user:pass@host:port/dbname)"
    )
    
    # Environment & Debug
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    
    # CORS
    CORS_ORIGINS: List[str] = ["*"]

    # Pagination Defaults
    DEFAULT_PAGE_LIMIT: int = 50
    MAX_PAGE_LIMIT: int = 100

    # AI Configuration (Stage 2 Semantic Evaluation)
    GEMINI_API_KEY: str | None = Field(
        default=None,
        description="Google Gemini API key for Stage-2 semantic evaluation"
    )
    GEMINI_MODEL: str = Field(
        default="gemini-1.5-flash",
        description="Google Gemini model name (e.g. gemini-1.5-flash, gemini-2.0-flash)"
    )
    AI_PROVIDER: str = Field(
        default="gemini",
        description="Active AI evaluation provider ('gemini', 'mock')"
    )
    AI_TIMEOUT_SECONDS: float = Field(
        default=10.0,
        description="Timeout in seconds for AI semantic evaluation calls"
    )
    # Notification Configuration (Stage 3 Dispatch)

    TELEGRAM_BOT_TOKEN: str | None = Field(
        default=None,
        description="Telegram bot token for notification delivery"
    )
    TELEGRAM_CHAT_ID: str | None = Field(
        default=None,
        description="Default Telegram chat ID for user notifications"
    )
    NOTIFICATION_PROVIDER: str = Field(
        default="telegram",
        description="Active notification provider ('telegram', 'mock')"
    )
    NOTIFICATION_TIMEOUT_SECONDS: float = Field(
        default=10.0,
        description="Timeout in seconds for notification provider dispatch"
    )

    # External Source Configuration (Phase 8 Multi-Source Adapters)
    BRABBLE_API_KEY: str | None = Field(
        default=None,
        description="API key for Brabble Hackathons & Competitions API"
    )
    BRABBLE_BASE_URL: str = Field(
        default="https://brabble.ai/api",
        description="Base URL for Brabble API"
    )
    HACKCLUB_BASE_URL: str = Field(
        default="https://events.hackclub.com/api",
        description="Base URL for Hack Club Events API"
    )
    THEIRSTACK_API_KEY: str | None = Field(
        default=None,
        description="API key for TheirStack Jobs Search API (optional, quota-constrained)"
    )
    THEIRSTACK_BASE_URL: str = Field(
        default="https://api.theirstack.com/v1",
        description="Base URL for TheirStack API"
    )

    model_config = SettingsConfigDict(
        env_file=(".env", "backend/.env"),
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )


settings = Settings()

