"""Optional Langfuse tracing for tutor requests."""

import logging
from collections.abc import Iterator
from contextlib import contextmanager
from functools import lru_cache

from langchain_core.callbacks import BaseCallbackHandler
from langfuse import Langfuse, propagate_attributes
from langfuse.langchain import CallbackHandler

from tutor.config import get_settings

logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def _warn_unavailable() -> None:
    logger.warning("Langfuse tracing could not be initialized; continuing without tracing.")


@lru_cache
def get_langfuse() -> Langfuse | None:
    settings = get_settings()
    if not settings.langfuse_public_key or settings.langfuse_secret_key is None:
        return None
    try:
        return Langfuse(
            public_key=settings.langfuse_public_key,
            secret_key=settings.langfuse_secret_key.get_secret_value(),
            host=settings.langfuse_host,
        )
    except Exception:
        _warn_unavailable()
        return None


def tracing_callbacks() -> list[BaseCallbackHandler]:
    try:
        if get_langfuse() is None:
            return []
        public_key = get_settings().langfuse_public_key
        if not public_key:
            return []
        return [CallbackHandler(public_key=public_key)]
    except Exception:
        _warn_unavailable()
        return []


@contextmanager
def trace_request(
    name: str,
    *,
    user_id: str,
    session_id: str | None,
    tags: list[str],
) -> Iterator[str | None]:
    try:
        client = get_langfuse()
    except Exception:
        _warn_unavailable()
        client = None
    if client is None:
        yield None
        return

    with (
        client.start_as_current_observation(as_type="span", name=name),
        propagate_attributes(user_id=user_id, session_id=session_id, tags=tags),
    ):
        yield client.get_current_trace_id()


def shutdown_tracing() -> None:
    try:
        client = get_langfuse()
        if client is not None:
            client.flush()
            client.shutdown()
    except Exception:
        _warn_unavailable()
