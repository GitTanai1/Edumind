from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    database_url: str = "sqlite:///./edumind-dev.db"
    environment: str = "development"
    frontend_url: str = "http://localhost:5173"
    clerk_issuer: str | None = None
    clerk_jwt_key: str | None = None
    clerk_jwks_url: str | None = None
    openai_api_key: str | None = None
    openai_model: str = "gpt-4.1-mini"
    openai_embedding_model: str = "text-embedding-3-small"
    embedding_dimensions: int = 1536
    tavily_api_key: str | None = None
    youtube_api_key: str | None = None
    supabase_url: str | None = None
    supabase_service_role_key: str | None = None
    supabase_storage_bucket: str = "documents"
    document_storage_mode: str = "local"
    local_document_dir: str = "data/documents"
    max_upload_bytes: int = 20 * 1024 * 1024

    @property
    def cors_origins(self) -> list[str]:
        return list({"http://localhost:5173", self.frontend_url.rstrip("/")})


@lru_cache
def get_settings() -> Settings:
    return Settings()
