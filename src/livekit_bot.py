import argparse
import asyncio
from datetime import datetime
from pathlib import Path
from typing import Optional
from uuid import uuid7
from zoneinfo import ZoneInfo
from loguru import logger

from core.bot import VoiceBotRunner
from core.types import ConversationInfoFrame, LiveKitRunnerArguments


async def configure_with_args(parser: Optional[argparse.ArgumentParser] = None):
    """Configure LiveKit room with command-line argument parsing.

    Args:
        parser: Optional argument parser. If None, creates a default one.

    Returns:
        Tuple containing server URL, authentication token, room name, and parsed arguments.

    Raises:
        Exception: If required LiveKit configuration is not provided via arguments or environment.
    """
    if not parser:
        parser = argparse.ArgumentParser(description="LiveKit AI SDK Bot Sample")

    parser.add_argument(
        "-r",
        "--room",
        type=str,
        required=False,
        help="Name of the LiveKit room to join",
    )

    parser.add_argument(
        "-u",
        "--url",
        type=str,
        required=False,
        help="URL of the LiveKit server",
    )

    parser.add_argument(
        "-t",
        "--token",
        type=str,
        required=False,
        help="Token for livekit agent",
    )

    args, _unknown = parser.parse_known_args()

    room_name = args.room
    url = args.url
    token = args.token

    if not room_name:
        raise Exception(
            "No LiveKit room specified. Use the -r/--room option from the command line."
        )

    if not url:
        raise Exception(
            "No LiveKit server URL specified. Use the -u/--url option from the command line."
        )

    if not token:
        raise Exception(
            "No LiveKit agent token specified. Use the -t/--token option from the command line."
        )

    return (url, token, room_name)


async def main():
    """Main bot entry point."""

    (url, token, room_name) = await configure_with_args()

    conversation_id = uuid7()

    body_data = dict[str, str]()

    now = datetime.now().astimezone(ZoneInfo("Asia/Kolkata"))
    body_data["call_time"] = now.strftime("%H:%M:%S")
    body_data["call_date"] = now.strftime("%b %d %Y")
    body_data["call_datetime_iso"] = now.isoformat()
    body_data["call_datetime"] = now.strftime("%b %d %Y, %H:%M:%S")

    prompt_file = Path.cwd() / "prompts/himanshu.md"
    with open(prompt_file, "r", encoding="utf-8") as f:
        system_prompt = f.read()

    conversation = ConversationInfoFrame(
        id=conversation_id,
        system_prompt=system_prompt,
        ref_id=str(conversation_id),
        stream_id=str(conversation_id) + "_STREAM",
        custom_params=body_data,
    )

    voice_agent_runner = VoiceBotRunner()

    runner_args = LiveKitRunnerArguments(room_name, token, url)

    success = await voice_agent_runner.run_bot(
        runner_args=runner_args,
        conversation=conversation,
    )

    logger.info(f"Bot stopped wit status {success}")


if __name__ == "__main__":
    asyncio.run(main())
