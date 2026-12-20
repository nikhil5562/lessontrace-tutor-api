from collections.abc import Callable, Generator
from contextlib import AbstractContextManager
from functools import lru_cache
from typing import Annotated

from fastapi import Depends
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import DeclarativeBase, Session

from tutor.config import get_settings


class Base(DeclarativeBase):
    pass


@lru_cache
def get_engine() -> Engine:
    return create_engine(get_settings().database_url, pool_pre_ping=True)


def get_session() -> Generator[Session, None, None]:
    """One session per request: commit if the endpoint succeeds, roll back if it raises."""
    with Session(get_engine()) as session, session.begin():
        yield session


# scope="function" commits before the response is sent, so a client that gets
# 201 can read the new row straight away.
SessionDep = Annotated[Session, Depends(get_session, scope="function")]

# A session per operation instead of one per request. Endpoints that call out
# to a slow LLM or tool use this, so no connection is checked out of the pool
# while the server is only waiting for the provider. Endpoints that only run
# fast queries keep the simpler request-scoped SessionDep above.
SessionFactory = Callable[[], AbstractContextManager[Session]]


def get_session_factory() -> SessionFactory:
    engine = get_engine()
    return lambda: Session(engine)


SessionFactoryDep = Annotated[SessionFactory, Depends(get_session_factory)]
