import asyncio
from pathlib import Path
import sys
from uuid import uuid7

from fastapi import APIRouter, HTTPException
from loguru import logger
from pipecat.runner.livekit import generate_token, generate_token_with_agent
from config.settings import app_settings

router = APIRouter()


@router.get("/api/v1/voice-agent/offer")
async def offer():

    # Create conversation context
    conversation_id = uuid7()
    room_name = f"web_{conversation_id}"
    room_url = app_settings.LIVEKIT_URL

    # Generate LiveKit room and tokens
    agent_token = generate_token_with_agent(
        room_name=room_name,
        participant_name="Agent",
        api_key=app_settings.LIVEKIT_API_KEY,
        api_secret=app_settings.LIVEKIT_API_SECRET,
    )

    user_token = generate_token(
        room_name=room_name,
        participant_name="User",
        api_key=app_settings.LIVEKIT_API_KEY,
        api_secret=app_settings.LIVEKIT_API_SECRET,
    )

    # Dispatch to worker
    try:
        file_path = Path.cwd() / "src/livekit_bot.py"

        cmd = [
            "uv",
            "run",
            str(file_path),
            "-r",
            room_name,
            "-u",
            room_url,
            "-t",
            agent_token,
        ]

        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=sys.stdout,
            stderr=sys.stderr,
        )

        logger.info(f"Started bot process pid={process.pid}")

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to start bot: {e}")

    return {
        "room": room_name,
        "token": user_token,
        "url": room_url,
    }
