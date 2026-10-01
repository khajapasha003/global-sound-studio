#!/bin/bash
set -e

echo "Starting deployment rollback sequence..."

# 1. Revert to previous git state if this was a git-based deployment
if [ -d ".git" ]; then
  echo "Reverting git state..."
  git checkout HEAD@{1}
fi

# 2. Database rollback safety check
# Note: We don't automatically rollback migrations unless explicitly told,
# but we can list the current migration status
if command -v supabase &> /dev/null; then
  echo "Checking database migration status..."
  supabase migration list || echo "Supabase CLI not configured for migrations"
fi

# 3. Restart services
echo "Restarting application services..."
if [ -f "toto/app/server.py" ]; then
  pkill -f "python3 toto/app/server.py" || true
  nohup python3 toto/app/server.py > /tmp/server.log 2>&1 &
fi

echo "Rollback complete. Check /tmp/server.log for status."
