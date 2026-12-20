"""Add learners and assign every conversation to an owner.

Existing conversations are deleted because step-3 development data has no owner.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: str | Sequence[str] | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "learners",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("token_hash", sa.Text(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("token_hash"),
    )
    op.execute("DELETE FROM conversations")
    op.add_column("conversations", sa.Column("learner_id", sa.Integer(), nullable=False))
    op.create_foreign_key(
        "conversations_learner_id_fkey",
        "conversations",
        "learners",
        ["learner_id"],
        ["id"],
        ondelete="CASCADE",
    )


def downgrade() -> None:
    op.drop_constraint("conversations_learner_id_fkey", "conversations", type_="foreignkey")
    op.drop_column("conversations", "learner_id")
    op.drop_table("learners")
