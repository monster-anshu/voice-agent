from dataclasses import dataclass
from pathlib import Path
from typing import Callable
import wave

import numpy as np
from loguru import logger
from pipecat.processors.audio.audio_buffer_processor import AudioBufferProcessor
from core.types import ConversationInfoFrame


def interleave_audio(user_audio: bytes, bot_audio: bytes) -> bytes:
    user = np.frombuffer(user_audio, dtype=np.int16)
    bot = np.frombuffer(bot_audio, dtype=np.int16)

    # Ensure equal length (important!)
    min_len = min(len(user), len(bot))
    user = user[:min_len]
    bot = bot[:min_len]

    # Interleave L/R
    stereo = np.empty(min_len * 2, dtype=np.int16)
    stereo[0::2] = user  # left
    stereo[1::2] = bot  # right

    return stereo.tobytes()


@dataclass
class Recording:
    audiobuffer: AudioBufferProcessor
    stop_recording: Callable[[], str]


def start_recording(conversation: ConversationInfoFrame):
    SAMPLE_RATE = 24000
    CHUNK_DURATION = 5  # seconds

    audiobuffer = AudioBufferProcessor(
        num_channels=2,
        enable_turn_audio=False,
        sample_rate=SAMPLE_RATE,
        buffer_size=SAMPLE_RATE * 2 * CHUNK_DURATION,
    )

    chunk_counter = {"count": 1}

    filename = f"recordings/conversation_{conversation.id}.wav"
    filename = Path.cwd() / f"recordings/conversation_{conversation.id}.wav"
    filename.parent.mkdir(parents=True, exist_ok=True)
    filename = str(filename)

    wav_file = wave.open(filename, "wb")
    wav_file.setnchannels(2)  # stereo
    wav_file.setsampwidth(2)  # 16-bit audio (adjust if needed)
    wav_file.setframerate(SAMPLE_RATE)

    @audiobuffer.event_handler("on_track_audio_data")
    async def on_chunk_ready(  # pyright: ignore[reportUnusedFunction]
        buffer: AudioBufferProcessor,
        user_audio: bytes,
        bot_audio: bytes,
        sample_rate: int,
        num_channels: int,
    ):
        stereo_audio = interleave_audio(user_audio, bot_audio)
        wav_file.writeframes(stereo_audio)

        chunk_counter["count"] += 1

    _closed = False

    def stop_recording() -> str:
        """Flush and close the WAV file. Returns the saved filename."""
        nonlocal _closed
        if not _closed:
            _closed = True
            wav_file.close()
            logger.info(f"Saved recording to {filename}")
        return filename

    return Recording(audiobuffer=audiobuffer, stop_recording=stop_recording)
