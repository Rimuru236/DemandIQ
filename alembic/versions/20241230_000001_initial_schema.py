"""Initial schema

Revision ID: 20241230_000001
Revises:
Create Date: 2024-12-30 00:00:01.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "20241230_000001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create tenants table
    op.create_table(
        "tenants",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("plan", sa.String(length=50), nullable=False, server_default="free"),
        sa.Column("timezone", sa.String(length=50), nullable=False, server_default="UTC"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    # Create users table
    op.create_table(
        "users",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "uq_users_email_lower",
        "users",
        [sa.text("lower(email)")],
        unique=True,
    )

    # Create tenant_members table
    op.create_table(
        "tenant_members",
        sa.Column("tenant_id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("role", sa.String(length=50), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("tenant_id", "user_id"),
        sa.CheckConstraint(
            "role IN ('owner', 'analyst', 'viewer')",
            name="ck_tenant_members_role",
        ),
    )

    # Create products table
    op.create_table(
        "products",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("tenant_id", sa.UUID(), nullable=False),
        sa.Column("sku", sa.String(length=100), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("category", sa.String(length=255), nullable=True),
        sa.Column("unit_cost", sa.Numeric(precision=14, scale=4), nullable=True),
        sa.Column("unit_price", sa.Numeric(precision=14, scale=4), nullable=True),
        sa.Column("lead_time_days", sa.Integer(), nullable=False, server_default="0"),
        sa.Column(
            "min_order_qty",
            sa.Numeric(precision=14, scale=4),
            nullable=False,
            server_default="0",
        ),
        sa.Column("pack_size", sa.Numeric(precision=14, scale=4), nullable=True),
        sa.Column("active", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("tenant_id", "sku", name="uq_products_tenant_sku"),
        sa.UniqueConstraint("tenant_id", "id", name="uq_products_tenant_id"),
        sa.CheckConstraint("lead_time_days >= 0", name="ck_products_lead_time_positive"),
        sa.CheckConstraint("min_order_qty >= 0", name="ck_products_moq_positive"),
        sa.CheckConstraint(
            "pack_size IS NULL OR pack_size > 0",
            name="ck_products_pack_size_positive",
        ),
    )

    # Create sales_daily table
    op.create_table(
        "sales_daily",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("tenant_id", sa.UUID(), nullable=False),
        sa.Column("product_id", sa.UUID(), nullable=False),
        sa.Column("store_id", sa.String(length=100), nullable=True),
        sa.Column("sales_date", sa.Date(), nullable=False),
        sa.Column("units_sold", sa.Numeric(precision=14, scale=4), nullable=False),
        sa.Column("revenue", sa.Numeric(precision=16, scale=4), nullable=True),
        sa.Column("unit_price", sa.Numeric(precision=14, scale=4), nullable=True),
        sa.Column("promo", sa.Boolean(), nullable=True),
        sa.Column("stock_on_hand", sa.Numeric(precision=14, scale=4), nullable=True),
        sa.Column("on_order", sa.Numeric(precision=14, scale=4), nullable=True),
        sa.Column("source", sa.String(length=255), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id", "product_id"],
            ["products.tenant_id", "products.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.CheckConstraint("units_sold >= 0", name="ck_sales_daily_units_positive"),
        sa.CheckConstraint(
            "revenue IS NULL OR revenue >= 0",
            name="ck_sales_daily_revenue_positive",
        ),
        sa.CheckConstraint(
            "unit_price IS NULL OR unit_price >= 0",
            name="ck_sales_daily_price_positive",
        ),
        sa.CheckConstraint(
            "stock_on_hand IS NULL OR stock_on_hand >= 0",
            name="ck_sales_daily_stock_positive",
        ),
        sa.CheckConstraint(
            "on_order IS NULL OR on_order >= 0",
            name="ck_sales_daily_on_order_positive",
        ),
    )
    op.create_index(
        "uq_sales_daily_series_date",
        "sales_daily",
        ["tenant_id", "product_id", sa.text("COALESCE(store_id, '__ALL__')"), "sales_date"],
        unique=True,
    )
    op.create_index(
        "ix_sales_daily_tenant_product_date",
        "sales_daily",
        ["tenant_id", "product_id", "sales_date"],
    )
    op.create_index(
        "ix_sales_daily_tenant_date",
        "sales_daily",
        ["tenant_id", "sales_date"],
    )

    # Create forecast_runs table
    op.create_table(
        "forecast_runs",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("tenant_id", sa.UUID(), nullable=False),
        sa.Column("model_version", sa.String(length=100), nullable=False),
        sa.Column("horizon_days", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=50), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "metrics",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default="{}",
        ),
        sa.Column(
            "configuration",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default="{}",
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("tenant_id", "id", name="uq_forecast_runs_tenant_id"),
        sa.CheckConstraint("horizon_days IN (7, 14, 28)", name="ck_forecast_runs_horizon"),
    )
    op.create_index(
        "ix_forecast_runs_tenant_status",
        "forecast_runs",
        ["tenant_id", "status"],
    )

    # Create forecasts table
    op.create_table(
        "forecasts",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("tenant_id", sa.UUID(), nullable=False),
        sa.Column("run_id", sa.UUID(), nullable=False),
        sa.Column("product_id", sa.UUID(), nullable=False),
        sa.Column("forecast_date", sa.Date(), nullable=False),
        sa.Column("yhat", sa.Numeric(precision=14, scale=4), nullable=False),
        sa.Column("lower_bound", sa.Numeric(precision=14, scale=4), nullable=True),
        sa.Column("upper_bound", sa.Numeric(precision=14, scale=4), nullable=True),
        sa.Column("model_version", sa.String(length=100), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id", "run_id"],
            ["forecast_runs.tenant_id", "forecast_runs.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id", "product_id"],
            ["products.tenant_id", "products.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "run_id", "product_id", "forecast_date", name="uq_forecasts_run_product_date"
        ),
        sa.CheckConstraint("yhat >= 0", name="ck_forecasts_yhat_positive"),
        sa.CheckConstraint(
            "lower_bound IS NULL OR lower_bound <= yhat",
            name="ck_forecasts_lower_bound",
        ),
        sa.CheckConstraint(
            "upper_bound IS NULL OR upper_bound >= yhat",
            name="ck_forecasts_upper_bound",
        ),
    )
    op.create_index(
        "ix_forecasts_tenant_product_date",
        "forecasts",
        ["tenant_id", "product_id", "forecast_date"],
    )

    # Create inventory_recommendations table
    op.create_table(
        "inventory_recommendations",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("tenant_id", sa.UUID(), nullable=False),
        sa.Column("product_id", sa.UUID(), nullable=False),
        sa.Column("forecast_run_id", sa.UUID(), nullable=True),
        sa.Column("as_of_date", sa.Date(), nullable=False),
        sa.Column(
            "demand_during_lead_time",
            sa.Numeric(precision=14, scale=4),
            nullable=False,
        ),
        sa.Column("safety_stock", sa.Numeric(precision=14, scale=4), nullable=False),
        sa.Column("reorder_point", sa.Numeric(precision=14, scale=4), nullable=False),
        sa.Column("suggested_qty", sa.Numeric(precision=14, scale=4), nullable=False),
        sa.Column("risk_level", sa.String(length=50), nullable=False),
        sa.Column(
            "calculation_details",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default="{}",
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id", "product_id"],
            ["products.tenant_id", "products.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id", "forecast_run_id"],
            ["forecast_runs.tenant_id", "forecast_runs.id"],
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_recommendations_tenant_risk_date",
        "inventory_recommendations",
        ["tenant_id", "risk_level", "as_of_date"],
    )
    op.create_index(
        "ix_recommendations_tenant_product",
        "inventory_recommendations",
        ["tenant_id", "product_id"],
    )

    # Create import_jobs table
    op.create_table(
        "import_jobs",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("tenant_id", sa.UUID(), nullable=False),
        sa.Column("status", sa.String(length=50), nullable=False, server_default="pending"),
        sa.Column("job_type", sa.String(length=50), nullable=False, server_default="sales"),
        sa.Column("object_key", sa.String(length=500), nullable=False),
        sa.Column("file_name", sa.String(length=255), nullable=True),
        sa.Column("file_hash", sa.String(length=64), nullable=True),
        sa.Column("rows_received", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("rows_accepted", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("rows_rejected", sa.Integer(), nullable=False, server_default="0"),
        sa.Column(
            "error_report",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default="{}",
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_import_jobs_tenant_status",
        "import_jobs",
        ["tenant_id", "status", "created_at"],
    )

    # Create model_versions table
    op.create_table(
        "model_versions",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("version", sa.String(length=100), nullable=False),
        sa.Column("algorithm", sa.String(length=100), nullable=False),
        sa.Column("artifact_uri", sa.String(length=500), nullable=False),
        sa.Column("training_data_hash", sa.String(length=64), nullable=False),
        sa.Column("feature_version", sa.String(length=100), nullable=False),
        sa.Column(
            "metrics",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default="{}",
        ),
        sa.Column(
            "status",
            sa.String(length=50),
            nullable=False,
            server_default="candidate",
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("version", name="uq_model_versions_version"),
    )


def downgrade() -> None:
    op.drop_table("model_versions")
    op.drop_table("import_jobs")
    op.drop_table("inventory_recommendations")
    op.drop_table("forecasts")
    op.drop_table("forecast_runs")
    op.drop_table("sales_daily")
    op.drop_table("products")
    op.drop_table("tenant_members")
    op.drop_table("users")
    op.drop_table("tenants")
