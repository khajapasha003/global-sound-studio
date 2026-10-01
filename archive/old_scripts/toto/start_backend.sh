#!/bin/bash
export PYTHONPATH=$PYTHONPATH:$(pwd)
export DOMAIN=localhost
export JWT_SECRET=debug_secret
export BIND_HOST=0.0.0.0
export PORT=8000

# Initialize DB if needed
python3 -m app.seed || true

# Start server
python3 -m app.server
