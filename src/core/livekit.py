import asyncio
from contextlib import asynccontextmanager
import json
from typing import Awaitable, Callable

import aiohttp
from pipecat.transports.livekit.transport import LiveKitTransport
from pipecat.pipeline.worker import PipelineWorker
from pipecat.processors.frameworks.rtvi import RTVIProcessor
from loguru import logger
import pipecat.processors.frameworks.rtvi.models as RTVI
from pipecat.transports.livekit.utils import LiveKitRESTHelper
from config.settings import app_settings


class LivekiSession:
    def __init__(
        self,
        transport: LiveKitTransport,
    ):
        self.transport = transport
        self.room_name = transport._client._room_name  # pyright: ignore[reportPrivateUsage]

    async def wait_for_participant(self, event: asyncio.Event, task: PipelineWorker):
        try:
            await asyncio.wait_for(event.wait(), timeout=10)
            logger.info("Participant joined within 10 seconds")
        except asyncio.TimeoutError:
            logger.warning("No participant joined in 10s, cancelling bot")
            await task.cancel()

    def setup_livekit(
        self,
        task: PipelineWorker,
        rtvi: RTVIProcessor,
        kick_start: Callable[..., Awaitable[None]],
    ):
        timeout_event = asyncio.Event()
        timeout_task = asyncio.create_task(
            self.wait_for_participant(timeout_event, task)
        )
        transport = self.transport

        @transport.event_handler("on_first_participant_joined")
        async def on_first_participant_joined(transport: LiveKitTransport, p_id: str):  # pyright: ignore[reportUnusedFunction]
            logger.info(f"Participant joined {p_id}")

            if not timeout_event.is_set():
                timeout_event.set()

            if not timeout_task.done():
                timeout_task.cancel()

            await kick_start()

        @transport.event_handler("on_data_received")
        async def on_data_received(transport: LiveKitTransport, data: str, p_id: str):  # pyright: ignore[reportUnusedFunction]
            json_data = json.loads(data)
            message = RTVI.Message(**json_data)
            await rtvi.handle_message(message)

        @transport.event_handler("on_participant_disconnected")
        async def on_participant_disconnected(transport: LiveKitTransport, p_id: str):  # pyright: ignore[reportUnusedFunction]
            logger.info(f"Participant disconnected {p_id}")
            await task.cancel()

    @asynccontextmanager
    async def livekit_rest_helper(self):
        session = aiohttp.ClientSession()
        try:
            yield LiveKitRESTHelper(
                api_key=app_settings.LIVEKIT_API_KEY or "",
                api_secret=app_settings.LIVEKIT_API_SECRET or "",
                api_url=app_settings.LIVEKIT_URL or "",
                aiohttp_session=session,
            )
        finally:
            await session.close()

    async def delete_room(self):
        try:
            async with self.livekit_rest_helper() as rest_helper:
                await rest_helper.delete_room_by_name(self.room_name)
                logger.debug(f"LiveKit room deleted: {self.room_name}")

        except Exception as exc:
            logger.error(f"Failed to delete LiveKit room {self.room_name}: {exc}")
