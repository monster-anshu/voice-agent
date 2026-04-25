from pipecat.services.smallest.tts import SmallestTTSService, SmallestTTSSettings
from config.settings import app_settings


def create_tts_service():

    settings = SmallestTTSSettings(
        voice="voice_B7Bq6ZgkJj",
        model="lightning-v3.1",
        language="auto",
    )

    service = SmallestTTSService(
        api_key=app_settings.SMALLEST_API_KEY,
        settings=settings,
    )

    return service
