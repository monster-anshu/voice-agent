from dataclasses import dataclass
from enum import Enum
from typing import Any
from uuid import UUID

from pipecat.frames.frames import SystemFrame


@dataclass
class ConversationPermissions:
    transfer_tool: bool = False


class CallType(str, Enum):
    WEB = "web"
    PSTN = "pstn"


class CallDirection(str, Enum):
    INBOUND = "inbound"
    OUTBOUND = "outbound"


@dataclass
class ConversationInfoFrame(SystemFrame):
    id: UUID

    def __init__(
        self,
        id: UUID,
        system_prompt: str,
        ref_id: str,
        stream_id: str,
        direction: CallDirection,
        user_id: int,
        custom_params: dict[str, Any],
        call_type: CallType,
        permissions: ConversationPermissions = ConversationPermissions(),
        chat: bool = False,
    ):
        self.name = "ConversationInfo"
        self.__post_init__()
        self.id = id  # type: ignore
        self.system_prompt = system_prompt
        self.ref_id = ref_id
        self.stream_id = stream_id
        self.user_id = user_id
        self.custom_params = custom_params
        self.permissions = permissions
        self.call_type = call_type
        self.direction = direction
        self.chat = chat
