import httpx

from backend.config.settings import Settings


class AIProviderError(RuntimeError):
    pass


class AIService:
    def __init__(self, settings: Settings):
        self.settings = settings

    async def generate_reply(self, messages: list[dict[str, str]]) -> str:
        if self.settings.ai_provider == "mock":
            latest = messages[-1]["content"]
            return f"I’m on it. I received: “{latest}”"
        if not self.settings.ai_api_key:
            raise AIProviderError("AI_API_KEY is required when AI_PROVIDER is not mock")
        payload = {"model": self.settings.ai_model, "messages": messages}
        headers = {"Authorization": f"Bearer {self.settings.ai_api_key}"}
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                response = await client.post(f"{self.settings.ai_base_url}/chat/completions", json=payload, headers=headers)
                response.raise_for_status()
                data = response.json()
                return data["choices"][0]["message"]["content"]
        except (httpx.HTTPError, KeyError, IndexError, TypeError) as exc:
            raise AIProviderError("The AI provider could not complete the request") from exc
