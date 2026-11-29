from datetime import datetime
from pathlib import Path
from uuid import uuid7
from zoneinfo import ZoneInfo

from core.types import ConversationInfoFrame


def build_conversation() -> ConversationInfoFrame:
    """Create a conversation with call-time variables and the default prompt."""
    conversation_id = uuid7()

    now = datetime.now().astimezone(ZoneInfo("Asia/Kolkata"))
    body_data = {
        "call_time": now.strftime("%H:%M:%S"),
        "call_date": now.strftime("%b %d %Y"),
        "call_datetime_iso": now.isoformat(),
        "call_datetime": now.strftime("%b %d %Y, %H:%M:%S"),
    }

    system_prompt = (Path.cwd() / "prompts/himanshu.md").read_text(encoding="utf-8")

    return ConversationInfoFrame(
        id=conversation_id,
        system_prompt=system_prompt,
        ref_id=str(conversation_id),
        stream_id=str(conversation_id) + "_STREAM",
        custom_params=body_data,
    )
