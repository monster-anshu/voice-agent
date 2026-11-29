from pipecat.frames.frames import Frame
from pipecat.turns.user_mute import BaseUserMuteStrategy


class ManualUserMuteStrategy(BaseUserMuteStrategy):
    """User mute toggled explicitly by code, not derived from frame state."""

    def __init__(self):
        super().__init__()
        self._muted = False

    def enable(self) -> None:
        self._muted = True

    def disable(self) -> None:
        self._muted = False

    async def process_frame(self, frame: Frame) -> bool:
        await super().process_frame(frame)
        return self._muted
