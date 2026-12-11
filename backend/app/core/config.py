from typing import List, Union
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "E-Commerce Customer Support AI Copilot"
    API_V1_PREFIX: str = "/api"

    # LLM Settings (loaded from env)
    GEMINI_API_KEY: str = ""
    GROQ_API_KEY: str = ""
    LOGFIRE_TOKEN: str = ""
    PRIMARY_MODEL: str
    FALLBACK_MODEL: str
    GUARDRAIL_MODEL: str

    # Embedding Settings (loaded from env)
    EMBEDDING_MODEL_NAME: str

    # Pure PostgreSQL Database URL (Must be supplied via environment variable or .env)
    DATABASE_URL: str

    # Auth & JWT Settings (loaded from env)
    JWT_SECRET: str
    JWT_ALGORITHM: str
    ACCESS_TOKEN_EXPIRY_SECONDS: int
    REFRESH_TOKEN_EXPIRY_DAYS: int
    EMAIL_TOKEN_EXPIRY_SECONDS: int
    APP_BASE_URL: str
    FRONTEND_URL: str
    REDIS_URL: str

    # Email Settings (loaded from env)
    MAIL_USERNAME: str = ""
    MAIL_PASSWORD: str = ""
    MAIL_FROM: str
    MAIL_PORT: int
    MAIL_SERVER: str
    MAIL_FROM_NAME: str
    MAIL_STARTTLS: bool = True
    MAIL_SSL_TLS: bool = False
    USE_CREDENTIALS: bool = True
    VALIDATE_CERTS: bool = True

    # Business Rules (loaded from env; single source of truth for refund auto-approval)
    AUTO_APPROVE_REFUND_LIMIT: float
    ORDER_NUMBER_PREFIX: str = "ORD-"
    TRACKING_NUMBER_PREFIX: str = "FX-"
    TICKET_NUMBER_PREFIX: str = "TK-"

    # CORS & Trusted Hosts
    CORS_ORIGINS: Union[str, List[str]] = []
    TRUSTED_HOSTS: Union[str, List[str]] = []

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore"
    )

    @staticmethod
    def _split_csv(value: Union[str, List[str]]) -> List[str]:
        if isinstance(value, str):
            if not value.strip():
                return []
            return [item.strip() for item in value.split(",") if item.strip()]
        return value

    @property
    def cors_origins_list(self) -> List[str]:
        return self._split_csv(self.CORS_ORIGINS)

    @property
    def trusted_hosts_list(self) -> List[str]:
        return self._split_csv(self.TRUSTED_HOSTS)

    @property
    def has_gemini(self) -> bool:
        return bool(self.GEMINI_API_KEY and self.GEMINI_API_KEY.strip())

    @property
    def has_groq(self) -> bool:
        return bool(self.GROQ_API_KEY and self.GROQ_API_KEY.strip())

    @property
    def is_dry_run(self) -> bool:
        return not self.has_gemini and not self.has_groq

    @property
    def active_model(self) -> str:
        """Return the configured primary or fallback LLM model identifier."""
        if self.has_gemini:
            return self.PRIMARY_MODEL
        if self.has_groq:
            return self.FALLBACK_MODEL
        raise RuntimeError(
            "No LLM API key configured. Set GEMINI_API_KEY or GROQ_API_KEY in the environment."
        )


settings = Settings()
