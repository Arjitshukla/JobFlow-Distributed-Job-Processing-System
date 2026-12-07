"""add idempotency key to jobs

Revision ID: f1c2721526dc
Revises: 8a84063fe2c5
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# Revision identifiers.
revision: str = "f1c2721526dc"
down_revision: Union[str, Sequence[str], None] = "8a84063fe2c5"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add idempotency key column to jobs table."""

    op.add_column(
        "jobs",
        sa.Column("idempotency_key", sa.String(length=255), nullable=True)
    )

    op.create_unique_constraint(
        "uq_jobs_idempotency_key",
        "jobs",
        ["idempotency_key"]
    )


def downgrade() -> None:
    """Remove idempotency key column."""

    op.drop_constraint(
        "uq_jobs_idempotency_key",
        "jobs",
        type_="unique"
    )

    op.drop_column("jobs", "idempotency_key")