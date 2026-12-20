"""Create a learner and print its bearer token once."""

import argparse
import hashlib
import secrets

from sqlalchemy import Engine
from sqlalchemy.orm import Session

from tutor.db import get_engine
from tutor.models import Learner


def create_learner(name: str, engine: Engine | None = None) -> str:
    token = secrets.token_urlsafe(32)
    with Session(engine or get_engine()) as session, session.begin():
        session.add(
            Learner(
                name=name,
                token_hash=hashlib.sha256(token.encode("utf-8")).hexdigest(),
            )
        )
    return token


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("name")
    args = parser.parse_args()
    print(create_learner(args.name))


if __name__ == "__main__":
    main()
