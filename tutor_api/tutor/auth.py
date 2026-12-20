"""Bearer-token authentication for learner-owned resources."""

import hashlib
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select

from tutor.db import SessionFactoryDep
from tutor.models import Learner

_bearer = HTTPBearer(auto_error=False)
BearerCredentials = Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)]


def get_current_learner(
    session_factory: SessionFactoryDep,
    credentials: BearerCredentials,
) -> Learner:
    if credentials is None:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "A valid bearer token is required.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token_hash = hashlib.sha256(credentials.credentials.encode("utf-8")).hexdigest()
    # One fast lookup in its own session. Sharing a request-scoped session here
    # would keep its connection checked out for the whole request, including
    # slow model calls. The returned object is detached; its columns are loaded.
    with session_factory() as session:
        learner = session.scalars(
            select(Learner).where(Learner.token_hash == token_hash)
        ).one_or_none()
        if learner is None:
            raise HTTPException(
                status.HTTP_401_UNAUTHORIZED,
                "A valid bearer token is required.",
                headers={"WWW-Authenticate": "Bearer"},
            )
        session.expunge(learner)
    return learner


CurrentLearner = Annotated[Learner, Depends(get_current_learner)]
