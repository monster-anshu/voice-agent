from pipecat.services.smallest.tts import SmallestTTSService, SmallestTTSSettings
from config.settings import app_settings


def create_tts_service():

    settings = SmallestTTSSettings(
        voice="anuja",
        model="lightning-v3.1",
    )

    service = SmallestTTSService(
        api_key=app_settings.SMALLEST_API_KEY,
        settings=settings,
    )

    return service
