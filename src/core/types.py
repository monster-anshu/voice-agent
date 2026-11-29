from dataclasses import dataclass
from enum import StrEnum
from typing import Any, Callable
from uuid import UUID

from pipecat.frames.frames import SystemFrame
from pipecat.runner.types import RunnerArguments
from pipecat.pipeline.worker import PipelineWorker
from typing import NotRequired, TypedDict


class EndedReason(StrEnum):
    CALL_TIMEOUT = "call_timeout"
    USER_IDLE_TIMEOUT = "user_idle_timeout"
    NO_PARTICIPANT = "no_participant"
    INVALID_SERVICE = "invalid_service"
    USER = "user"
    UNKNOWN = "unknown"


@dataclass
class ConversationInfoFrame(SystemFrame):
    id: UUID

    def __init__(
        self,
        id: UUID,
        system_prompt: str,
        ref_id: str,
        stream_id: str,
        custom_params: dict[str, Any],
        chat: bool = False,
    ):
        self.name = "ConversationInfo"
        self.__post_init__()
        self.id = id  # type: ignore
        self.system_prompt = system_prompt
        self.ref_id = ref_id
        self.stream_id = stream_id
        self.custom_params = custom_params
        self.chat = chat
        self.ended_reason: str | None = None


@dataclass
class LiveKitRunnerArguments(RunnerArguments):
    room_name: str
    token: str
    url: str


class LLMHistoryMessage(TypedDict):
    role: str
    content: str
    timestamp: str
    user_id: NotRequired[str]


@dataclass
class CallTimeout:
    timeout: int = 600
    message: str = "Bye"


GetTaskType = Callable[[], PipelineWorker | None]
