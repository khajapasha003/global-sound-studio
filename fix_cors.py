import sys
sys.path.append('toto')
from app import server
import os

with open('toto/app/server.py', 'r') as f:
    content = f.read()

# Ensure FastAPI middleware includes expose_headers and allow_credentials
# We search for CORSMiddleware configuration
if 'CORSMiddleware' in content:
    # We update it to be more permissive for this specific local setup
    content = content.replace(
        'allow_credentials=True,',
        'allow_credentials=True, expose_headers=["set-cookie"],'
    )
    with open('toto/app/server.py', 'w') as f:
        f.write(content)
    print("Updated CORS middleware")
