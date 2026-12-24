"""Runtime configuration. Every value can be overridden with an environment variable."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[2]


class MatchWeights(BaseSettings):
    """Starting weights for the compatibility score. They are product hypotheses, not constants of nature."""

    model_config = SettingsConfigDict(env_prefix="MATCH_WEIGHT_")

    technical: float = 0.40
    experience: float = 0.25
    role: float = 0.15
    evidence: float = 0.10
    preferences: float = 0.10

    @model_validator(mode="after")
    def _sum_to_one(self) -> "MatchWeights":
        total = self.technical + self.experience + self.role + self.evidence + self.preferences
        if abs(total - 1.0) > 1e-6:
            raise ValueError(f"MATCH_WEIGHT_* values must add up to 1.0, got {total}")
        return self


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BACKEND_ROOT / ".env", extra="ignore")

    environment: Literal["development", "test", "production"] = "development"
    database_url: str = f"sqlite:///{BACKEND_ROOT / 'careerforge.db'}"
    allowed_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    session_days: int = 14
    log_level: str = "INFO"

    # Files
    storage_dir: Path = BACKEND_ROOT / "storage"
    max_upload_mb: int = 5
    max_document_pages: int = 15

    # Job discovery
    worker_in_api: bool = True
    sync_on_startup: bool = True
    default_sync_hours: int = 12
    live_window_hours: int = 48
    provider_timeout_seconds: float = 30.0
    provider_user_agent: str = "CareerForge/1.0 (job discovery; contact via repository issues)"
    demo_data: bool = False
    adzuna_app_id: str = ""
    adzuna_app_key: str = ""
    github_token: str = ""
    # Points every provider host at a recorded-response server. Used for offline development only.
    provider_replay_url: str = ""

    # Optional language model (any endpoint that speaks the OpenAI chat-completions format)
    llm_base_url: str = ""
    llm_api_key: str = ""
    llm_model: str = ""
    llm_fallback_model: str = ""
    llm_timeout_seconds: float = 45.0
    llm_max_retries: int = 2
    llm_max_output_tokens: int = 1400
    llm_daily_budget_usd: float = 1.0
    llm_daily_requests_per_user: int = 60
    llm_input_cost_per_million: float = 0.0
    llm_output_cost_per_million: float = 0.0

    weights: MatchWeights = Field(default_factory=MatchWeights)

    @property
    def llm_enabled(self) -> bool:
        return bool(self.llm_base_url and self.llm_model)

    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    @property
    def origins(self) -> list[str]:
        return [o.strip().rstrip("/") for o in self.allowed_origins.split(",") if o.strip()]

    @model_validator(mode="after")
    def _production_guards(self) -> "Settings":
        if self.is_production:
            if self.database_url.startswith("sqlite"):
                raise ValueError("Production needs PostgreSQL. Set DATABASE_URL.")
            if "*" in self.allowed_origins:
                raise ValueError("ALLOWED_ORIGINS cannot be a wildcard in production.")
            if self.provider_replay_url:
                raise ValueError("PROVIDER_REPLAY_URL is a development tool and must be empty in production.")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
