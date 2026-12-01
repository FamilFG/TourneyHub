"""Add token_version column to users for JWT revocation on password changes.

Revision ID: 20261201_0003
Revises: 20261128_0002
Create Date: 2026-12-01 23:45:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261201_0003"
down_revision: str | Sequence[str] | None = "20261128_0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Add token_version column defaulting to 0."""
    op.add_column(
        "users",
        sa.Column("token_version", sa.Integer(), nullable=False, server_default="0"),
    )


def downgrade() -> None:
    """Drop token_version column from users."""
    op.drop_column("users", "token_version")
