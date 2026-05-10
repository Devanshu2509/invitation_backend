from supabase import create_client, Client
from core.config import SUPABASE_URL, SUPABASE_KEY

if SUPABASE_URL and SUPABASE_KEY:
    supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
else:
    # Fallback or mock for local dev if needed, or just let it fail gracefully
    supabase = None
    print("Warning: SUPABASE_URL or SUPABASE_KEY is missing. Supabase client not initialized.")
