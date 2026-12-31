from database.supabase_client import supabase

print("Cliente Supabase inicializado correctamente")

# Consultar una tabla
response = supabase.table("players").select("*").limit(5).execute()

print(response.data)