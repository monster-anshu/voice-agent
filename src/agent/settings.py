from dataclasses import dataclass, field
from enum import Enum

from core.types import CallTimeout


class FirstMessageMode(int, Enum):
    SYSTEM = 1
    STATIC = 2
    USER = 3


@dataclass
class AgentSettings:
    user_idle_timeout: int = 50
    record: bool = True
    first_message_mode: FirstMessageMode = FirstMessageMode.SYSTEM
    first_message: str = ""
    observe: bool = False
    opening_interruptible: bool = False
    silence_timeout_attempts: int = 3
    call_timeout: CallTimeout = field(default_factory=CallTimeout)
