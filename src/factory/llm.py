from pipecat.services.openai.base_llm import BaseOpenAILLMService
from config.settings import app_settings


def create_llm_service():

    settings = BaseOpenAILLMService.Settings(
        max_completion_tokens=150,
        temperature=1.0,
        extra=dict(),
        model="google/gemma-4-26B-A4B-it",
    )

    llm_service = BaseOpenAILLMService(
        base_url=app_settings.OPENAI_API_URL,
        api_key=app_settings.OPENAI_API_KEY,
        settings=settings,
    )

    return llm_service, False
