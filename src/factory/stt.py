from pipecat.services.soniox.stt import SonioxSTTService, SonioxSTTSettings
from pipecat.transcriptions.language import Language
from config.settings import app_settings


def create_stt_service():
    settings = SonioxSTTSettings(
        model="stt-rt-v4",
        language_hints=[Language.HI, Language.EN],
        enable_speaker_diarization=False,
        enable_language_identification=False,
        language_hints_strict=True,
    )

    service = SonioxSTTService(
        api_key=app_settings.SONIOX_API_KEY,
        settings=settings,
    )

    return service
