"""Product repository."""

from typing import Sequence
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from apps.api.app.models.product import Product
from apps.api.app.repositories.base import TenantScopedRepository


class ProductRepository(TenantScopedRepository[Product]):
    """Repository for product operations with tenant isolation."""

    def __init__(self, session: AsyncSession, tenant_id: UUID):
        super().__init__(session, Product, tenant_id)

    async def get_by_sku(self, sku: str) -> Product | None:
        """Get product by SKU within tenant."""
        stmt = select(Product).where(
            Product.tenant_id == self.tenant_id,
            Product.sku == sku.strip(),
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_active(
        self,
        skip: int = 0,
        limit: int = 100,
    ) -> Sequence[Product]:
        """Get all active products for tenant."""
        stmt = (
            select(Product)
            .where(
                Product.tenant_id == self.tenant_id,
                Product.active == True,
            )
            .order_by(Product.sku)
            .offset(skip)
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def count_active(self) -> int:
        """Count active products for tenant."""
        stmt = (
            select(func.count())
            .select_from(Product)
            .where(
                Product.tenant_id == self.tenant_id,
                Product.active == True,
            )
        )
        result = await self.session.execute(stmt)
        return result.scalar() or 0

    async def get_by_category(
        self,
        category: str,
        skip: int = 0,
        limit: int = 100,
    ) -> Sequence[Product]:
        """Get products by category."""
        stmt = (
            select(Product)
            .where(
                Product.tenant_id == self.tenant_id,
                Product.category == category,
                Product.active == True,
            )
            .order_by(Product.sku)
            .offset(skip)
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_categories(self) -> list[str]:
        """Get distinct categories for tenant."""
        stmt = (
            select(Product.category)
            .where(
                Product.tenant_id == self.tenant_id,
                Product.category.isnot(None),
            )
            .distinct()
            .order_by(Product.category)
        )
        result = await self.session.execute(stmt)
        return [row[0] for row in result.all() if row[0]]

    async def sku_exists(self, sku: str, exclude_id: UUID | None = None) -> bool:
        """Check if SKU exists for tenant."""
        stmt = select(func.count()).where(
            Product.tenant_id == self.tenant_id,
            Product.sku == sku.strip(),
        )
        if exclude_id:
            stmt = stmt.where(Product.id != exclude_id)
        result = await self.session.execute(stmt)
        return (result.scalar() or 0) > 0

    async def create_product(
        self,
        sku: str,
        name: str,
        **kwargs,
    ) -> Product:
        """Create a new product for tenant."""
        product = Product(
            tenant_id=self.tenant_id,
            sku=sku.strip(),
            name=name,
            **kwargs,
        )
        return await self.create(product)

    async def search(
        self,
        query: str,
        skip: int = 0,
        limit: int = 100,
    ) -> Sequence[Product]:
        """Search products by SKU or name."""
        search_term = f"%{query}%"
        stmt = (
            select(Product)
            .where(
                Product.tenant_id == self.tenant_id,
                Product.active == True,
                (Product.sku.ilike(search_term) | Product.name.ilike(search_term)),
            )
            .order_by(Product.sku)
            .offset(skip)
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()
