#!/bin/bash
# toto/deploy/tunnel.sh
# One-command script to establish a secure tunnel for local development or remote management.

DOMAIN="totomimi.com"
IP="35.154.47.136"
LOCAL_PORT=8000
REMOTE_PORT=8000

echo "🚀 Toto & Mimi: Establishing Secure Development Tunnel..."
echo "Local: http://localhost:$LOCAL_PORT -> Remote: $DOMAIN:$REMOTE_PORT"
echo "Press Ctrl+C to stop."

ssh -N -L $LOCAL_PORT:127.0.0.1:$REMOTE_PORT ubuntu@$IP
