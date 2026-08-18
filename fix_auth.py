import os
import sys
from pathlib import Path

# Add project root to path
sys.path.append(os.getcwd())

# Mock FastAPI dependencies since they aren't available but are imported
import types
fastapi = types.ModuleType("fastapi")
fastapi.Depends = lambda x: x
fastapi.HTTPException = Exception
fastapi.Request = object
fastapi.Response = object
sys.modules["fastapi"] = fastapi

# Import app.auth manually
import importlib.util
spec = importlib.util.spec_from_file_location("app.auth", "app/auth.py")
auth = importlib.util.module_from_spec(spec)
sys.modules["app.auth"] = auth
spec.loader.exec_module(auth)

# Create the user
try:
    uid = auth.create_user("pasha@example.com", "PashaAdmin2026!", "admin")
    print(f"Successfully created admin user with ID {uid}")
except ValueError as e:
    print(f"User already exists or error: {e}")
except Exception as e:
    print(f"Error: {e}")
