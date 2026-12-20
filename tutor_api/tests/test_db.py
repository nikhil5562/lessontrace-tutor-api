import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, delete, select
from sqlalchemy.orm import Session

from tutor.db import get_session
from tutor.models import Conversation, Learner


def test_get_session_commits_on_success_and_rolls_back_on_error(
    engine: Engine, learner: Learner
) -> None:
    succeeding = get_session()
    next(succeeding).add(Conversation(title="kept", learner_id=learner.id))
    with pytest.raises(StopIteration):
        next(succeeding)

    failing = get_session()
    next(failing).add(Conversation(title="lost", learner_id=learner.id))
    with pytest.raises(RuntimeError):
        failing.throw(RuntimeError("the endpoint failed"))

    with Session(engine) as session, session.begin():
        titles = list(session.scalars(select(Conversation.title)))
        session.execute(delete(Conversation))
    assert titles == ["kept"]


@pytest.mark.usefixtures("engine")
def test_the_models_match_the_migrations() -> None:
    command.check(Config("alembic.ini"))
