from pipecat.runner.types import SmallWebRTCRunnerArguments

from core.bot import VoiceBotRunner
from core.conversation import build_conversation


async def bot(runner_args: SmallWebRTCRunnerArguments):
    """Main bot entry point."""
    await VoiceBotRunner().run_bot(
        runner_args=runner_args,
        conversation=build_conversation(),
    )


if __name__ == "__main__":
    from pipecat.runner.run import main

    main()
