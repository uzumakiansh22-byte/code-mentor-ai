"""Compatibility exports for the provider-agnostic AI service."""

from utils.ai_service import AIService, get_ai_service

GeminiService = AIService


def get_gemini_service() -> AIService:
    """Keep existing route imports working while using Gemini/NVIDIA routing."""
    return get_ai_service()
