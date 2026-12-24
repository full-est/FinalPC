"""Store costs, preset prices, category rules and stock thresholds."""

import sqlalchemy as sa
from alembic import op

revision = "719a0c42b861"
down_revision = "9c0a4f775633"
branch_labels = None
depends_on = None


def upgrade() -> None:
    for table, field in (("components", "cost_price"), ("order_items", "unit_cost")):
        op.add_column(table, sa.Column(field, sa.Numeric(12, 2), nullable=True))
        op.create_check_constraint(f"{field}_non_negative", table, f"{field} >= 0")
    op.add_column("builds", sa.Column("sale_price", sa.Numeric(12, 2), nullable=True))
    op.create_check_constraint("preset_price", "builds", "sale_price IS NULL OR (is_preset AND sale_price >= 0)")
    op.add_column("stock", sa.Column("low_stock_threshold", sa.Integer, nullable=False, server_default="5"))
    op.create_check_constraint("threshold_non_negative", "stock", "low_stock_threshold >= 0")
    op.add_column("categories", sa.Column("is_required", sa.Boolean, nullable=False, server_default=sa.false()))
    op.add_column("categories", sa.Column("max_quantity", sa.Integer, nullable=False, server_default="8"))
    op.add_column("categories", sa.Column("sort_order", sa.Integer, nullable=False, server_default="100"))
    op.create_check_constraint("max_quantity_positive", "categories", "max_quantity > 0")
    op.execute("""
        UPDATE categories SET
            is_required = slug IN ('cpu', 'motherboard', 'ram', 'storage', 'psu', 'case'),
            max_quantity = CASE WHEN slug IN ('cpu', 'motherboard', 'psu', 'case', 'cooler') THEN 1 ELSE 8 END,
            sort_order = COALESCE(array_position(
                ARRAY['cpu','motherboard','ram','gpu','storage','psu','case','cooler'], slug::text
            ), 100)
    """)


def downgrade() -> None:
    for table, column in (
        ("categories", "sort_order"), ("categories", "max_quantity"), ("categories", "is_required"),
        ("stock", "low_stock_threshold"), ("builds", "sale_price"),
        ("order_items", "unit_cost"), ("components", "cost_price"),
    ):
        op.drop_column(table, column)
