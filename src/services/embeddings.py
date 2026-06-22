import hashlib
import math

from langchain_openai import OpenAIEmbeddings

from src.core.config import get_settings


class EmbeddingService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.client = (
            OpenAIEmbeddings(
                api_key=self.settings.openai_api_key,
                model=self.settings.embedding_model,
                dimensions=self.settings.embedding_dimensions,
            )
            if self.settings.has_openai
            else None
        )

    def embed(self, text: str) -> list[float]:
        if self.client:
            return self.client.embed_query(text)
        # Stable local fallback for demos/tests; never presented as semantic AI output.
        vector = [0.0] * self.settings.embedding_dimensions
        for token in text.casefold().split():
            digest = hashlib.sha256(token.encode()).digest()
            index = int.from_bytes(digest[:4], "big") % len(vector)
            vector[index] += 1.0 if digest[4] % 2 else -1.0
        norm = math.sqrt(sum(value * value for value in vector)) or 1.0
        return [value / norm for value in vector]

