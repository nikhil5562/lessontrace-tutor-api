"""Serialize learner requests and reserve conservative daily token budgets."""

from datetime import UTC, datetime, time, timedelta
from math import ceil

from langchain_core.callbacks import UsageMetadataCallbackHandler
from sqlalchemy import Engine, func, select
from sqlalchemy.orm import Session

from tutor.config import get_settings
from tutor.db import get_engine
from tutor.models import Learner, UsageRecord


class RateLimited(Exception):
    def __init__(self, retry_after_s: int) -> None:
        super().__init__("The request rate limit was exceeded.")
        self.retry_after_s = retry_after_s


class BudgetExceeded(Exception):
    def __init__(self, retry_after_s: int) -> None:
        super().__init__("The daily token budget was exceeded.")
        self.retry_after_s = retry_after_s


def reserve(engine: Engine, learner_id: int, kind: str, reserved_tokens: int) -> int:
    settings = get_settings()
    with Session(engine) as session, session.begin():
        locked_learner_id = session.scalar(
            select(Learner.id).where(Learner.id == learner_id).with_for_update()
        )
        if locked_learner_id is None:
            raise ValueError("The learner does not exist.")

        now = datetime.now(UTC)
        window_start = now - timedelta(seconds=60)
        recent_records = list(
            session.scalars(
                select(UsageRecord.created_at)
                .where(
                    UsageRecord.learner_id == learner_id,
                    UsageRecord.created_at >= window_start,
                )
                .order_by(UsageRecord.created_at)
            )
        )
        if len(recent_records) >= settings.rate_limit_per_minute:
            retry_after_s = max(
                1,
                ceil((recent_records[0] + timedelta(seconds=60) - now).total_seconds()),
            )
            raise RateLimited(retry_after_s)

        midnight = datetime.combine(now.date(), time.min, tzinfo=UTC)
        spent = session.scalar(
            select(
                func.coalesce(
                    func.sum(
                        func.coalesce(
                            UsageRecord.input_tokens + UsageRecord.output_tokens,
                            UsageRecord.reserved_tokens,
                        )
                    ),
                    0,
                )
            ).where(
                UsageRecord.learner_id == learner_id,
                UsageRecord.created_at >= midnight,
            )
        )
        if reserved_tokens > 0 and int(spent or 0) + reserved_tokens > settings.daily_token_budget:
            next_midnight = midnight + timedelta(days=1)
            retry_after_s = max(1, ceil((next_midnight - now).total_seconds()))
            raise BudgetExceeded(retry_after_s)

        record = UsageRecord(
            learner_id=learner_id,
            kind=kind,
            reserved_tokens=reserved_tokens,
        )
        session.add(record)
        session.flush()
        return record.id


def settle(engine: Engine, usage_id: int, input_tokens: int, output_tokens: int) -> None:
    with Session(engine) as session, session.begin():
        record = session.get(UsageRecord, usage_id)
        if record is None:
            raise ValueError("The usage reservation does not exist.")
        record.input_tokens = input_tokens
        record.output_tokens = output_tokens


def settle_from_callback(
    usage_id: int,
    usage: UsageMetadataCallbackHandler,
    *,
    succeeded: bool,
) -> tuple[int, int]:
    input_tokens = sum(item["input_tokens"] for item in usage.usage_metadata.values())
    output_tokens = sum(item["output_tokens"] for item in usage.usage_metadata.values())
    if succeeded or usage.usage_metadata:
        settle(get_engine(), usage_id, input_tokens, output_tokens)
    return input_tokens, output_tokens
