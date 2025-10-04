from typing import Optional
from django.conf import settings
from .providers import (
    LLMResponse,
    MockLLM,
    OpenAIProvider,
    GeminiProvider,
)

def _pick_provider(name: Optional[str]) -> str:
    """Normalize provider name and default to settings/env."""
    p = (name or getattr(settings, "LLM_PROVIDER_DEFAULT", "mock")).lower()
    return p if p in {"mock", "openai", "gemini"} else "mock"

def generate(
    provider: Optional[str],
    prompt: str,
    model: Optional[str] = None,
    openai_key: str = "",
    gemini_key: str = "",
) -> LLMResponse:
    """
    Main LLM router.
    Returns LLMResponse(text=...); empty text if LLM is disabled.
    """
    if not getattr(settings, "LLM_ENABLED", True):
        return LLMResponse(text="")

    p = _pick_provider(provider)

    if p == "gemini":
        return GeminiProvider(model=model).generate(
            prompt, model=model, gemini_key=gemini_key
        )
    if p == "openai":
        return OpenAIProvider(model=model).generate(
            prompt, model=model, openai_key=openai_key
        )
    # mock (default)
    return MockLLM(model=model).generate(prompt, model=model)

def generate_text(
    prompt: str,
    provider: Optional[str] = None,
    model: Optional[str] = None,
    openai_key: str = "",
    gemini_key: str = "",
) -> str:
    """Convenience wrapper that returns just the text."""
    return (generate(provider, prompt, model, openai_key, gemini_key).text or "").strip()
