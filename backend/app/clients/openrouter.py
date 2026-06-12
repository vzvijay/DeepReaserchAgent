from enum import Enum

from openai import AsyncOpenAI


class ModelTier(str, Enum):
    STRONG = "strong"
    FAST = "fast"


class OpenRouterClient:
    def __init__(
        self,
        api_key: str,
        strong_model: str,
        fast_model: str,
        base_url: str = "https://openrouter.ai/api/v1",
    ):
        self._strong = strong_model
        self._fast = fast_model
        self._aclient = AsyncOpenAI(
            api_key=api_key,
            base_url=base_url,
        )

    def model_for(self, tier: ModelTier) -> str:
        return self._strong if tier == ModelTier.STRONG else self._fast

    async def complete(
        self, tier: ModelTier, system: str, user: str, max_tokens: int = 2000
    ) -> str:
        response = await self._aclient.chat.completions.create(
            model=self.model_for(tier),
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            max_tokens=max_tokens,
        )
        return response.choices[0].message.content
