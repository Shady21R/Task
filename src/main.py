import asyncio

import uvicorn
from uvicorn import Config
from app import create_app
from core.config import settings
from core.logger import get_logger

logger = get_logger(__name__)

app = create_app()

async def run():
    config = Config(app, host="0.0.0.0", port=settings.PORT)
    server = uvicorn.Server(config=config)
    tasks = (asyncio.create_task(server.serve()),)

    await asyncio.wait(tasks)

if __name__ == "__main__":
    loop = asyncio.get_event_loop()
    loop.run_until_complete(run())