from functools import lru_cache
from utils.openrouter_service import OpenRouterService

class GeminiService(OpenRouterService):
    pass

@lru_cache
def get_gemini_service() -> GeminiService:
    return GeminiService()
