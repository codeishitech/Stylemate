from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# Always resolve backend/.env regardless of which folder uvicorn/pytest runs from
ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    """Typed application configuration loaded from environment variables / backend/.env."""

    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Comma-separated list of frontend origins allowed by CORS
    allowed_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Optional until M3 (Supabase integration)
    supabase_url: str | None = None
    supabase_anon_key: str | None = None
    supabase_service_role_key: str | None = None

    # Active embedding model identifier (selected via M4 benchmark)
    active_model_name: str = "Marqo/marqo-fashionSigLIP"

    # Local/container cache directory for ONNX model weights (gitignored)
    model_cache_dir: str = str(Path(__file__).resolve().parents[2] / ".hf_cache")

    @property
    def allowed_origins_list(self) -> list[str]:
        """Convert comma-separated ALLOWED_ORIGINS string into a clean list."""
        return [origin.strip() for origin in self.allowed_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance so .env is only read once."""
    return Settings()
