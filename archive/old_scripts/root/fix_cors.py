import sys
sys.path.append('toto')
from app import server
import os

with open('toto/app/server.py', 'r') as f:
    content = f.read()

# Make CORS extremely permissive for local testing
if 'CORSMiddleware' in content:
    content = content.replace(
        'allow_origins=["*"],',
        'allow_origin_regex="http://localhost:.*",',
    )
    # Ensure allow_credentials is True
    if 'allow_credentials=True' not in content:
        content = content.replace('allow_origins', 'allow_credentials=True, allow_origins')
    
    with open('toto/app/server.py', 'w') as f:
        f.write(content)
    print("Updated CORS middleware to use regex for localhost")
