from functools import lru_cache

from supabase import Client, create_client

from app.core.config import get_settings


class SupabaseConfigError(RuntimeError):
    """Raised when required Supabase environment variables are missing."""


@lru_cache
def get_supabase_client() -> Client:
    """Return a cached read-only Supabase client using the public anon key.

    Writes happen only in trusted ingestion notebooks using service_role via
    cloud secrets — never through this API client.
    """
    settings = get_settings()

    if not settings.supabase_url or not settings.supabase_anon_key:
        raise SupabaseConfigError(
            "SUPABASE_URL and SUPABASE_ANON_KEY must be set in backend/.env."
        )

    return create_client(settings.supabase_url, settings.supabase_anon_key)
