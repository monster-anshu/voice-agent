from pipecat.runner.types import RunnerArguments, SmallWebRTCRunnerArguments
from pipecat.transports.base_transport import TransportParams

from .types import LiveKitRunnerArguments, ConversationInfoFrame


def prepare_transport(
    runner_args: RunnerArguments,
    conversation: ConversationInfoFrame,
):
    transport = None
    audio_out_mixer = None
    audio_in_filter = None

    match runner_args:
        case SmallWebRTCRunnerArguments():
            from pipecat.transports.smallwebrtc.transport import SmallWebRTCTransport

            transport = SmallWebRTCTransport(
                params=TransportParams(
                    audio_in_enabled=True,
                    audio_out_enabled=True,
                    audio_out_mixer=audio_out_mixer,
                    audio_in_filter=audio_in_filter,
                ),
                webrtc_connection=runner_args.webrtc_connection,
            )

        case LiveKitRunnerArguments():
            from pipecat.transports.livekit.transport import (
                LiveKitParams,
                LiveKitTransport,
            )

            transport = LiveKitTransport(
                params=LiveKitParams(
                    audio_in_enabled=not conversation.chat,
                    audio_out_enabled=not conversation.chat,
                    audio_out_mixer=audio_out_mixer,
                    audio_in_filter=audio_in_filter,
                ),
                room_name=runner_args.room_name,
                token=runner_args.token,
                url=runner_args.url,
            )

        case _:
            raise RuntimeError("Invalid Transport")

    return transport
