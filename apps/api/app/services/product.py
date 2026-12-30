"""Product service."""

from decimal import Decimal
from typing import Any, Sequence
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from apps.api.app.models.product import Product
from apps.api.app.repositories.product import ProductRepository


class ProductError(Exception):
    """Product operation error."""

    def __init__(self, message: str, code: str = "product_error"):
        self.message = message
        self.code = code
        super().__init__(message)


class ProductService:
    """Service for product operations with tenant isolation."""

    def __init__(self, session: AsyncSession, tenant_id: UUID):
        self.session = session
        self.tenant_id = tenant_id
        self.product_repo = ProductRepository(session, tenant_id)

    async def create_product(
        self,
        sku: str,
        name: str,
        category: str | None = None,
        unit_cost: Decimal | None = None,
        unit_price: Decimal | None = None,
        lead_time_days: int = 0,
        min_order_qty: Decimal = Decimal("0"),
        pack_size: Decimal | None = None,
    ) -> Product:
        """Create a new product."""
        # Check SKU uniqueness
        if await self.product_repo.sku_exists(sku):
            raise ProductError(f"SKU '{sku}' already exists", "sku_exists")

        product = await self.product_repo.create_product(
            sku=sku,
            name=name,
            category=category,
            unit_cost=unit_cost,
            unit_price=unit_price,
            lead_time_days=lead_time_days,
            min_order_qty=min_order_qty,
            pack_size=pack_size,
        )
        return product

    async def get_product(self, product_id: UUID) -> Product:
        """Get product by ID."""
        product = await self.product_repo.get_by_id(product_id)
        if not product:
            raise ProductError("Product not found", "product_not_found")
        return product

    async def get_product_by_sku(self, sku: str) -> Product | None:
        """Get product by SKU."""
        return await self.product_repo.get_by_sku(sku)

    async def list_products(
        self,
        skip: int = 0,
        limit: int = 100,
        active_only: bool = True,
    ) -> tuple[Sequence[Product], int]:
        """List products with pagination."""
        if active_only:
            products = await self.product_repo.get_active(skip, limit)
            total = await self.product_repo.count_active()
        else:
            products = await self.product_repo.get_all(skip, limit)
            total = await self.product_repo.count()

        return products, total

    async def update_product(
        self,
        product_id: UUID,
        **kwargs: Any,
    ) -> Product:
        """Update a product."""
        product = await self.product_repo.get_by_id(product_id)
        if not product:
            raise ProductError("Product not found", "product_not_found")

        # Filter out None values
        update_data = {k: v for k, v in kwargs.items() if v is not None}

        if update_data:
            product = await self.product_repo.update(product, update_data)

        return product

    async def deactivate_product(self, product_id: UUID) -> Product:
        """Deactivate a product (soft delete)."""
        product = await self.product_repo.get_by_id(product_id)
        if not product:
            raise ProductError("Product not found", "product_not_found")

        product = await self.product_repo.update(product, {"active": False})
        return product

    async def activate_product(self, product_id: UUID) -> Product:
        """Reactivate a product."""
        product = await self.product_repo.get_by_id(product_id)
        if not product:
            raise ProductError("Product not found", "product_not_found")

        product = await self.product_repo.update(product, {"active": True})
        return product

    async def search_products(
        self,
        query: str,
        skip: int = 0,
        limit: int = 100,
    ) -> Sequence[Product]:
        """Search products by SKU or name."""
        return await self.product_repo.search(query, skip, limit)

    async def get_categories(self) -> list[str]:
        """Get all product categories."""
        return await self.product_repo.get_categories()
