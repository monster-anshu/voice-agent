class LivekiSession:
    def setup_livekit(
        self,
        transport: LiveKitTransport,
        task: PipelineTask,
        rtvi: RTVIProcessor,
        kick_start: Callable[..., Awaitable[None]],
    ):
        timeout_event = asyncio.Event()
        timeout_task = asyncio.create_task(
            self.wait_for_participant(timeout_event, task)
        )

        @transport.event_handler("on_first_participant_joined")
        async def on_first_participant_joined(
            transport: LiveKitTransport, participant_id: str
        ):  # pyright: ignore[reportUnusedFunction]
            logger.info(f"Participant joined {participant_id}")

            if not timeout_event.is_set():
                timeout_event.set()

            if not timeout_task.done():
                timeout_task.cancel()

            await kick_start()

        @transport.event_handler("on_data_received")
        async def on_data_received(
            transport: LiveKitTransport, data: str, participant_id: str
        ):  # pyright: ignore[reportUnusedFunction]
            json_data = json.loads(data)
            message = RTVI.Message(**json_data)
            await rtvi.handle_message(message)

        @transport.event_handler("on_participant_disconnected")
        async def on_participant_disconnected(
            transport: LiveKitTransport, participant_id: str
        ):  # pyright: ignore[reportUnusedFunction]
            logger.info(f"Participant disconnected {participant_id}")
            await task.cancel()

    @asynccontextmanager
    async def livekit_rest_helper(self):
        session = aiohttp.ClientSession()
        try:
            yield LiveKitRESTHelper(
                api_key=settings.LIVEKIT_API_KEY or "",
                api_secret=settings.LIVEKIT_API_SECRET or "",
                api_url=settings.LIVEKIT_URL or "",
                aiohttp_session=session,
            )
        finally:
            await session.close()
