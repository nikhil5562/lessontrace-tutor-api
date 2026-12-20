"""Turn text into vectors. The rest of the code depends on Embedder, not on one model."""

from collections.abc import Sequence
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Protocol

from fastapi import Depends
from fastembed import TextEmbedding

from tutor.config import get_settings


class Embedder(Protocol):
    model_name: str

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]: ...

    def embed_query(self, text: str) -> list[float]: ...


class FastEmbedEmbedder:
    """A small open model that runs on the CPU, so embedding needs no API key."""

    def __init__(
        self, model_name: str, query_prefix: str = "", cache_dir: Path | None = None
    ) -> None:
        self.model_name = model_name
        self._query_prefix = query_prefix
        if cache_dir is None:
            cache_dir = get_settings().model_cache_dir
        self._model = TextEmbedding(
            model_name, cache_dir=str(cache_dir) if cache_dir is not None else None
        )

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        return [vector.tolist() for vector in self._model.embed(list(texts))]

    def embed_query(self, text: str) -> list[float]:
        vector: list[float] = next(iter(self._model.embed([self._query_prefix + text]))).tolist()
        return vector


@lru_cache
def get_embedder() -> Embedder:
    settings = get_settings()
    return FastEmbedEmbedder(
        settings.embedding_model,
        settings.embedding_query_prefix,
        settings.model_cache_dir,
    )


EmbedderDep = Annotated[Embedder, Depends(get_embedder)]
