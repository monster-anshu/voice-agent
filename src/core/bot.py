import asyncio
import gc
import time
from pathlib import Path
from typing import Any

from loguru import logger
from pipecat.audio.vad.vad_analyzer import VADParams
from pipecat.frames.frames import (
    CancelFrame,
    EndFrame,
    Frame,
    InterruptionFrame,
    LLMRunFrame,
    TTSSpeakFrame,
)
from pipecat.observers.base_observer import BaseObserver
from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.worker import PipelineParams, PipelineWorker
from pipecat.processors.aggregators.llm_context import LLMContext, LLMContextMessage
from pipecat.processors.aggregators.llm_response_universal import (
    AssistantTurnStoppedMessage,
    LLMAssistantAggregator,
    LLMContextAggregatorPair,
    LLMUserAggregator,
    LLMUserAggregatorParams,
    UserTurnStoppedMessage,
)
from pipecat.processors.frame_processor import FrameProcessor
from pipecat.runner.types import (
    RunnerArguments,
)
from pipecat.services.stt_service import STTService
from pipecat.services.tts_service import TTSService
from pipecat.transports.base_transport import BaseTransport
from pipecat.turns.empty_user_turn import EmptyUserTurnConfig
from pipecat.turns.user_mute import (
    BaseUserMuteStrategy,
    FirstSpeechUserMuteStrategy,
    FunctionCallUserMuteStrategy,
)
from pipecat.turns.user_turn_strategies import (
    UserTurnStrategies,
)
from agent.settings import AgentSettings, FirstMessageMode
from core.idle_handler import IdleHandler
from core.livekit import LivekiSession
from core.recording import start_recording
from core.transport import prepare_transport
from core.user_mute import ManualUserMuteStrategy
from core.types import CallTimeout, ConversationInfoFrame, EndedReason, LLMHistoryMessage
from factory.llm import create_llm_service
from factory.stt import create_stt_service
from factory.tts import create_tts_service
from pipecat.workers.runner import WorkerRunner
from pipecat.transports.livekit.transport import LiveKitTransport

from pipecat.audio.vad.silero import SileroVADAnalyzer


class VoiceBotRunner:
    LIVEKIT_MAX_SESSION_TIME = 600

    def __init__(self):

        self.task: PipelineWorker | None = None
        self.recording = None
        self.agent_settings = AgentSettings()
        self.messages = []
        self._timeout_mute: ManualUserMuteStrategy | None = None
        self._kicked_off = False

    async def run_bot(
        self,
        runner_args: RunnerArguments,
        conversation: ConversationInfoFrame,
    ):
        return await self._run_bot(runner_args, conversation)

    async def _handle_timeout(self, call_timeout: CallTimeout):
        """End the call once it has run for call_timeout.timeout seconds."""
        await asyncio.sleep(call_timeout.timeout)

        task = self.task
        if not task or task.has_finished():
            return

        logger.debug(f"Call timeout reached after {call_timeout.timeout}s, ending call")

        # Block user audio/interruptions so a barge-in can't cut the goodbye short.
        if self._timeout_mute:
            self._timeout_mute.enable()

        frames: list[Frame] = [InterruptionFrame()]
        if call_timeout.message:
            frames.append(TTSSpeakFrame(call_timeout.message, append_to_context=False))
        frames.append(EndFrame(EndedReason.CALL_TIMEOUT))

        await task.queue_frames(frames)

    async def _run_bot(
        self,
        runner_args: RunnerArguments,
        conversation: ConversationInfoFrame,
    ) -> bool:
        logger.info("Starting bot")

        is_chat = conversation.chat

        transport = prepare_transport(
            runner_args,
            conversation,
        )

        agent_settings = self.agent_settings

        llm_service, is_voice_to_voice = create_llm_service()

        if not llm_service:
            logger.error("Invalid services")
            return False

        stt_service: list[STTService] = []
        tts_service: list[TTSService] = []

        task: PipelineWorker | None = None

        system_prompt = conversation.system_prompt

        self.messages: list[LLMContextMessage] = [
            {
                "role": "system",
                "content": system_prompt,
            },
        ]

        context = LLMContext(
            messages=self.messages,
        )

        vad_analyzer = SileroVADAnalyzer(
            params=VADParams(
                start_secs=0.30,
                stop_secs=0.30,
                min_volume=0.5,
                confidence=0.7,
            ),
        )

        user_mute_strategies: list[BaseUserMuteStrategy] = [
            FunctionCallUserMuteStrategy(),
        ]

        if (
            not is_chat
            and agent_settings.first_message_mode != FirstMessageMode.USER
            and not agent_settings.opening_interruptible
        ):
            user_mute_strategies.append(FirstSpeechUserMuteStrategy())

        self._timeout_mute = ManualUserMuteStrategy()
        user_mute_strategies.append(self._timeout_mute)

        user_params = LLMUserAggregatorParams(
            vad_analyzer=vad_analyzer,
            # Silence in chat means reading/typing, not dead air.
            user_idle_timeout=0 if is_chat else agent_settings.user_idle_timeout,
            user_turn_strategies=UserTurnStrategies(),
            user_mute_strategies=user_mute_strategies,
            # A VAD-started turn cancels the in-flight LLM run; if it ends with no
            # transcript the bot would go silent. Re-run the LLM for such turns.
            empty_user_turn=EmptyUserTurnConfig(max_consecutive_recoveries=5),
        )

        context_aggregator = LLMContextAggregatorPair(
            context,
            user_params=user_params,
        )

        if not is_chat and agent_settings.record:
            self.recording = start_recording(conversation)

        if not is_voice_to_voice and not is_chat:
            stt = create_stt_service()
            stt_service.append(stt)

        if not is_voice_to_voice and not is_chat:
            tts = create_tts_service()
            if tts:
                tts_service.append(tts)

        logger.info(f"STT Service {stt_service}")
        logger.info(f"TTS Service {tts_service}")
        logger.info(f"LLM Service {llm_service}")

        frameProcessors: list[FrameProcessor] = [
            transport.input(),
            *stt_service,
            context_aggregator.user(),
            llm_service,
            *tts_service,
            transport.output(),
            *([self.recording.audiobuffer] if self.recording else []),
            context_aggregator.assistant(),
        ]

        llm_service._function_call_timeout_secs = 60  # pyright: ignore[reportPrivateUsage]

        pipeline = Pipeline(frameProcessors)

        pipelineParams = PipelineParams(
            enable_metrics=True,
            enable_usage_metrics=True,
            enable_heartbeats=False,
        )

        idle_handler = IdleHandler(threshold=agent_settings.silence_timeout_attempts)

        user_aggregator = context_aggregator.user()
        assistant_aggregator = context_aggregator.assistant()

        @user_aggregator.event_handler("on_user_turn_idle")
        async def on_user_turn_idle(aggregator: LLMUserAggregator):  # pyright: ignore[reportUnusedFunction]
            await idle_handler.handle_idle(aggregator)

        @user_aggregator.event_handler("on_user_turn_started")
        async def on_user_turn_started(aggregator: LLMUserAggregator, strategy: Any):  # pyright: ignore[reportUnusedFunction]
            idle_handler.reset()

        history: list[LLMHistoryMessage] = []

        @user_aggregator.event_handler("on_user_turn_stopped")
        async def on_user_turn_stopped(  # pyright: ignore[reportUnusedFunction]
            aggregator: LLMUserAggregator,
            strategy: str,
            message: UserTurnStoppedMessage,
        ):
            if not message.content:
                return

            tr: LLMHistoryMessage = {
                "role": "user",
                "content": message.content,
                "timestamp": message.timestamp,
            }

            if message.user_id is not None:
                tr["user_id"] = message.user_id

            history.append(tr)

        @assistant_aggregator.event_handler("on_assistant_turn_stopped")
        async def on_assistant_turn_stopped(  # pyright: ignore[reportUnusedFunction]
            aggregator: LLMAssistantAggregator, message: AssistantTurnStoppedMessage
        ):
            tr: LLMHistoryMessage = {
                "role": "assistant",
                "content": message.content,
                "timestamp": message.timestamp,
            }

            history.append(tr)

        observers: list[BaseObserver] = []

        task = PipelineWorker(
            pipeline,
            params=pipelineParams,
            observers=observers,
            conversation_id=str(conversation.id),
            enable_tracing=True,
            enable_turn_tracking=True,
            enable_rtvi=True,
            idle_timeout_secs=60,
        )

        self.task = task

        whisker = self._attach_whisker(task, conversation) if agent_settings.observe else None

        @transport.event_handler("on_client_connected")
        async def on_client_connected(transport: BaseTransport, client: Any):  # pyright: ignore[reportUnusedFunction]
            logger.info("Client connected")
            await self.kick_start()

        @transport.event_handler("on_client_disconnected")
        async def on_client_disconnected(transport: BaseTransport, client: Any):  # pyright: ignore[reportUnusedFunction]
            logger.info("Client disconnected")
            await task.cancel(reason=EndedReason.USER)

        call_timeout = agent_settings.call_timeout
        if isinstance(transport, LiveKitTransport) and (
            not call_timeout.timeout or call_timeout.timeout > self.LIVEKIT_MAX_SESSION_TIME
        ):
            call_timeout.timeout = self.LIVEKIT_MAX_SESSION_TIME

        call_timeout_task: asyncio.Task[None] | None = None

        @task.event_handler("on_pipeline_started")
        async def on_pipeline_started(event: str, frame: Frame):  # pyright: ignore[reportUnusedFunction]
            nonlocal call_timeout_task
            logger.info(f"Pipeline ready in {time.perf_counter() - setup_started_at:.3f}s")
            if call_timeout.timeout:
                call_timeout_task = asyncio.create_task(self._handle_timeout(call_timeout))

            if (
                not is_voice_to_voice
                and not is_chat
                and (not stt_service or not tts_service)
            ):
                logger.error("Invalid services")
                await task.cancel(reason=EndedReason.INVALID_SERVICE)

        @task.event_handler("on_pipeline_finished")
        async def on_pipeline_finished(event: str, frame: EndFrame | CancelFrame):  # pyright: ignore[reportUnusedFunction]
            if self.recording:
                self.recording.stop_recording()

            default = EndedReason.UNKNOWN if isinstance(frame, EndFrame) else EndedReason.USER
            conversation.ended_reason = frame.reason or default
            logger.info(f"Call ended: {conversation.ended_reason}")

            if call_timeout_task:
                call_timeout_task.cancel()

        livekit_sesison = None
        if isinstance(transport, LiveKitTransport):
            livekit_sesison = LivekiSession(transport)
            livekit_sesison.setup_livekit(task, self.kick_start)

        setup_started_at = time.perf_counter()
        runner = WorkerRunner(handle_sigint=False, force_gc=True)

        try:
            await runner.add_workers(task)
            if whisker:
                await runner.add_workers(whisker)
            setup_started_at = time.perf_counter()
            await runner.run()

            for leftover in task.task_manager.current_tasks():  # pyright: ignore[reportUnknownVariableType, reportUnknownMemberType]
                if not leftover.done():
                    leftover.cancel()

            if livekit_sesison:
                await livekit_sesison.delete_room()
        finally:
            if self.recording:
                self.recording.stop_recording()
            self.task = None
            gc.collect()

        return True

    def _attach_whisker(self, worker: PipelineWorker, conversation: ConversationInfoFrame):
        """Record the pipeline to whisker/{conversation_id}.whisk.

        The sink is a runner peer that never finishes on its own, so end it with
        the pipeline or the runner (auto_end) never returns.
        """
        from pipecat_whisker import WhiskerFile

        whisker_dir = Path.cwd() / "whisker"
        whisker_dir.mkdir(exist_ok=True)
        sink = WhiskerFile(str(whisker_dir / f"{conversation.id}.whisk"))
        worker.add_observer(sink.create_observer(worker))

        @worker.event_handler("on_pipeline_finished")
        async def end_whisker(event: str, frame: EndFrame | CancelFrame):  # pyright: ignore[reportUnusedFunction]
            await sink.end(reason="pipeline finished")

        return sink

    async def kick_start(self):
        # LiveKit fires both on_client_connected and on_first_participant_joined.
        if self._kicked_off or not self.task:
            return
        self._kicked_off = True

        if self.recording:
            await self.recording.audiobuffer.start_recording()

        agent_settings = self.agent_settings
        task = self.task
        messages = self.messages

        if agent_settings.first_message_mode == FirstMessageMode.USER:
            return

        if agent_settings.first_message_mode == FirstMessageMode.SYSTEM:
            messages.append({"role": "user", "content": "Hello."})
            await task.queue_frames([LLMRunFrame()])
        elif agent_settings.first_message_mode == FirstMessageMode.STATIC:
            message = agent_settings.first_message or ""
            await task.queue_frames([TTSSpeakFrame(message, append_to_context=True)])
