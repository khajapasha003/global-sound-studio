import asyncio
import time
from fastapi import BackgroundTasks

# Existing global sync state
SYNC_STATE = {
    "youtube": {"last_sync": None, "status": "idle", "error": None, "progress": 0},
    "instagram": {"last_sync": None, "status": "idle", "error": None, "progress": 0},
}
SYNC_QUEUE = []

async def sync_worker():
    while True:
        if SYNC_QUEUE:
            platform = SYNC_QUEUE.pop(0)
            try:
                SYNC_STATE[platform]["status"] = "running"
                SYNC_STATE[platform]["progress"] = 10
                await asyncio.sleep(2) # Simulate work
                SYNC_STATE[platform]["progress"] = 50
                await asyncio.sleep(2)
                SYNC_STATE[platform]["progress"] = 100
                SYNC_STATE[platform]["status"] = "idle"
                SYNC_STATE[platform]["last_sync"] = time.time()
            except Exception as e:
                SYNC_STATE[platform]["error"] = str(e)
                SYNC_STATE[platform]["status"] = "idle"
        await asyncio.sleep(1)

# In your FastAPI lifespan or app setup:
# asyncio.create_task(sync_worker())
