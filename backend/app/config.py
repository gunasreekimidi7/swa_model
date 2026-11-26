from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    database_url: str = ""
    cors_origins: str = "http://localhost:8000,http://127.0.0.1:8000"
    admin_username: str = "admin"
    admin_password_hash: str = ""
    session_secret: str = ""
    session_secure: bool = False
    consent_policy_version: str = "2026-11"
    research_retention_days: int = 730
    analytics_retention_days: int = 180
    model_version: str = "swa-model-v1"
    quiz_version: str = "v1.0"
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def origins(self):
        return [x.strip() for x in self.cors_origins.split(",") if x.strip()]

@lru_cache
def get_settings():
    return Settings()
