
from utils.supabase_client import get_supabase_client

try:
    supabase = get_supabase_client()

    # Check connection by accessing farmer_profiles table
    response = supabase.table("farmer_profiles").select("id").limit(1).execute()

    print("Supabase connection successful!")
    print("Farmer profiles table is accessible.")

except Exception as e:
    print("Supabase connection failed.")
    print("Error:", e)
