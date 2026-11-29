from pipecat.frames.frames import (
    EndWorkerFrame,
    LLMMessagesAppendFrame,
    TTSSpeakFrame,
)
from pipecat.processors.aggregators.llm_response_universal import (
    LLMUserAggregator,
)
from pipecat.processors.frame_processor import FrameDirection

from core.types import EndedReason


class IdleHandler:
    """Helper class to manage user idle retry logic."""

    def __init__(self, threshold: int = 3):
        self._retry_count = 0
        self.threshold = threshold
        self._ended = False

    def reset(self):
        """Reset the retry count when user becomes active."""
        self._retry_count = 0

    async def handle_idle(self, aggregator: LLMUserAggregator):
        """Handle user idle event with escalating prompts."""
        if self._ended:
            # End already sent; ignore idle events fired before shutdown completes.
            return

        self._retry_count += 1

        if self._retry_count == 1:
            # First attempt: Add a gentle prompt to the conversation
            message = {
                "role": "system",
                "content": "The user has been quiet. Politely and briefly ask if they're still there.",
            }
            await aggregator.push_frame(LLMMessagesAppendFrame([message], run_llm=True))
        elif self._retry_count < self.threshold:
            # Second attempt: More direct prompt
            message = {
                "role": "system",
                "content": "The user is still inactive. Ask if they'd like to continue our conversation.",
            }
            await aggregator.push_frame(LLMMessagesAppendFrame([message], run_llm=True))
        else:
            # Third attempt: End the conversation
            self._ended = True
            await aggregator.push_frame(
                TTSSpeakFrame(
                    "It seems like you're busy right now. Have a nice day!",
                    append_to_context=True,
                )
            )
            await aggregator.push_frame(EndWorkerFrame(EndedReason.USER_IDLE_TIMEOUT), FrameDirection.UPSTREAM)
