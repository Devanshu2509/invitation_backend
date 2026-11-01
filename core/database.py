from supabase import create_client, Client
from core.config import SUPABASE_URL, SUPABASE_KEY, SUPABASE_SERVICE_ROLE_KEY

# Shared client for public reads and token validation only.
# Never call sign_in / sign_up / refresh_session on it: supabase-py keeps the
# resulting session on the client, which would leak one user's identity into
# every other request served by this process. Use new_client() for those.
if SUPABASE_URL and SUPABASE_KEY:
    supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
else:
    # Fallback or mock for local dev if needed, or just let it fail gracefully
    supabase = None
    print("Warning: SUPABASE_URL or SUPABASE_KEY is missing. Supabase client not initialized.")

# Client for admin routes; falls back to the shared client without a service role key
if SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY:
    admin_db: Client = create_client(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY)
else:
    admin_db = supabase


def new_client() -> Client:
    """Throwaway client for auth calls that create a session (sign up, sign in, refresh)."""
    return create_client(SUPABASE_URL, SUPABASE_KEY)


def user_client(access_token: str) -> Client:
    """Per-request client whose database queries run as the given user (RLS applies)."""
    client = create_client(SUPABASE_URL, SUPABASE_KEY)
    client.postgrest.auth(access_token)
    return client
