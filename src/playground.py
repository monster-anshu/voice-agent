from datetime import datetime
from pathlib import Path
from uuid import uuid7
from zoneinfo import ZoneInfo

from pipecat.runner.types import SmallWebRTCRunnerArguments

from core.bot import VoiceBotRunner
from core.types import ConversationInfoFrame


async def bot(runner_args: SmallWebRTCRunnerArguments):
    """Main bot entry point."""

    conversation_id = uuid7()
    call_id = "1234567890"

    body_data = dict(customer_number="+917505064723")
    body_data["call_id"] = call_id

    body_data["customer_name"] = "Rohit kumar"
    body_data["company_name"] = "HSBC"
    body_data["due_amount"] = "2700 INR"
    body_data["original_due_date"] = "27 march 2026"
    body_data["account_id"] = "1234567890"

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
        ref_id=call_id,
        stream_id=str(conversation_id) + "_STREAM",
        custom_params=body_data,
    )

    voice_agent_runner = VoiceBotRunner()

    await voice_agent_runner.run_bot(
        runner_args=runner_args,
        conversation=conversation,
    )


if __name__ == "__main__":
    from pipecat.runner.run import main

    main()
