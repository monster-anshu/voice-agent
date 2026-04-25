import os
import sys

from dotenv import load_dotenv
from loguru import logger


load_dotenv(override=True)


class Settings:
    """Application settings loaded from environment variables."""

    # Environment
    ENVIRONMENT: str = os.environ.get("ENVIRONMENT", "development")
    LOG_LEVEL: str = os.environ.get("LOG_LEVEL", "DEBUG")

    # AI Provider API Keys
    OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "")
    OPENAI_API_URL = os.environ.get("OPENAI_API_URL", "")
    SONIOX_API_KEY = os.environ.get("SONIOX_API_KEY", "")
    SMALLEST_API_KEY = os.environ.get("SMALLEST_API_KEY", "")

    # LiveKit
    LIVEKIT_API_KEY = os.environ.get("LIVEKIT_API_KEY", "")
    LIVEKIT_API_SECRET = os.environ.get("LIVEKIT_API_SECRET", "")
    LIVEKIT_URL = os.environ.get("LIVEKIT_URL", "")


# Global instance
app_settings = Settings()


def setup_logger():
    logger.remove()
    logger.configure(extra={"pid": os.getpid()})  # Default values
    LOG_FORMAT = (
        "<level>(pid={extra[pid]})</level> | "
        "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
        "<level>{level: <8}</level> | "
        "<level>{message}</level> | "
        "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
    )

    logger.add(sys.stdout, format=LOG_FORMAT, level=app_settings.LOG_LEVEL)
