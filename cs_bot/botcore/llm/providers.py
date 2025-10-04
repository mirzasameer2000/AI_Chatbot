from dataclasses import dataclass
from typing import Protocol, Optional
from django.conf import settings

# ---- types ----
@dataclass
class LLMResponse:
    text: str

class LLMProvider(Protocol):
    def generate(self, prompt: str, model: Optional[str] = None,
                 openai_key: str = "", gemini_key: str = "") -> LLMResponse: ...

# ---- Mock (free, default) ----
class MockLLM:
    def __init__(self, model: Optional[str] = None) -> None:
        self.model = model or getattr(settings, "LLM_MODEL_DEFAULT", "local-rule")

    def generate(self, prompt: str, model: Optional[str] = None,
                 openai_key: str = "", gemini_key: str = "") -> LLMResponse:
        p = (prompt or "").lower()
        if "password" in p:
            txt = "It looks like a password issue. Try Account → Security → Reset password. If it fails, reply here."
        elif "billing" in p or "invoice" in p:
            txt = "For billing questions, check Billing → Invoices. If a charge looks wrong, share the invoice ID."
        else:
            txt = "Thanks! I created a support ticket. Please add screenshots or steps to reproduce."
        return LLMResponse(text=txt)

# ---- OpenAI (optional) ----
class OpenAIProvider:
    def __init__(self, model: Optional[str] = None) -> None:
        self.model = model or getattr(settings, "OPENAI_MODEL", "gpt-4o-mini")

    def generate(self, prompt: str, model: Optional[str] = None,
                 openai_key: str = "", gemini_key: str = "") -> LLMResponse:
        # fall back to mock if no key or SDK
        key = openai_key or getattr(settings, "OPENAI_API_KEY", "")
        if not key:
            return MockLLM(self.model).generate(prompt)
        try:
            from openai import OpenAI  # pip install openai
        except Exception:
            return MockLLM(self.model).generate(prompt)

        client = OpenAI(api_key=key)
        resp = client.chat.completions.create(
            model=(model or self.model),
            messages=[
                {"role": "system", "content": "You are a helpful customer support assistant."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.2,
        )
        return LLMResponse(text=resp.choices[0].message.content or "")

# ---- Gemini (optional) ----
class GeminiProvider:
    def __init__(self, model: Optional[str] = None) -> None:
        self.model = model or getattr(settings, "GEMINI_MODEL", "gemini-1.5-flash")

    def generate(self, prompt: str, model: Optional[str] = None,
                 openai_key: str = "", gemini_key: str = "") -> LLMResponse:
        key = gemini_key or getattr(settings, "GEMINI_API_KEY", "")
        if not key:
            return MockLLM(self.model).generate(prompt)
        try:
            import google.generativeai as genai  # pip install google-generativeai
        except Exception:
            return MockLLM(self.model).generate(prompt)

        genai.configure(api_key=key)
        mdl = genai.GenerativeModel(model or self.model)
        out = mdl.generate_content(prompt)
        return LLMResponse(text=getattr(out, "text", "").strip())

# ---- factory ----
def get_provider(name: str | None):
    name = (name or getattr(settings, "LLM_PROVIDER_DEFAULT", "mock")).lower()
    if name == "openai": return OpenAIProvider()
    if name == "gemini": return GeminiProvider()
    return MockLLM()
