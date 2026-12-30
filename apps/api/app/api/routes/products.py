"""Product endpoints."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from apps.api.app.core.database import get_db_session
from apps.api.app.schemas.common import PaginationMeta
from apps.api.app.schemas.product import (
    ProductCreate,
    ProductListResponse,
    ProductResponse,
    ProductUpdate,
)
from apps.api.app.services.product import ProductError, ProductService
from apps.api.app.api.deps import Tenant, AnalystOrOwner

router = APIRouter()


@router.get(
    "",
    response_model=ProductListResponse,
    summary="List products",
)
async def list_products(
    ctx: Tenant,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(50, ge=1, le=100, description="Items per page"),
    active_only: bool = Query(True, description="Filter to active products only"),
) -> ProductListResponse:
    """
    List products for the current workspace.

    Supports pagination and filtering by active status.
    """
    product_service = ProductService(session, ctx.tenant_id)

    skip = (page - 1) * page_size
    products, total = await product_service.list_products(
        skip=skip,
        limit=page_size,
        active_only=active_only,
    )

    total_pages = (total + page_size - 1) // page_size

    return ProductListResponse(
        items=[
            ProductResponse(
                id=p.id,
                sku=p.sku,
                name=p.name,
                category=p.category,
                unit_cost=p.unit_cost,
                unit_price=p.unit_price,
                lead_time_days=p.lead_time_days,
                min_order_qty=p.min_order_qty,
                pack_size=p.pack_size,
                active=p.active,
                created_at=p.created_at,
            )
            for p in products
        ],
        meta=PaginationMeta(
            page=page,
            page_size=page_size,
            total_items=total,
            total_pages=total_pages,
            has_next=page < total_pages,
            has_prev=page > 1,
        ),
    )


@router.post(
    "",
    response_model=ProductResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create product",
)
async def create_product(
    data: ProductCreate,
    ctx: AnalystOrOwner,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> ProductResponse:
    """
    Create a new product.

    Requires analyst or owner role.
    """
    product_service = ProductService(session, ctx.tenant_id)

    try:
        product = await product_service.create_product(
            sku=data.sku,
            name=data.name,
            category=data.category,
            unit_cost=data.unit_cost,
            unit_price=data.unit_price,
            lead_time_days=data.lead_time_days,
            min_order_qty=data.min_order_qty,
            pack_size=data.pack_size,
        )
        return ProductResponse(
            id=product.id,
            sku=product.sku,
            name=product.name,
            category=product.category,
            unit_cost=product.unit_cost,
            unit_price=product.unit_price,
            lead_time_days=product.lead_time_days,
            min_order_qty=product.min_order_qty,
            pack_size=product.pack_size,
            active=product.active,
            created_at=product.created_at,
        )
    except ProductError as e:
        if e.code == "sku_exists":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=e.message,
            )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=e.message,
        )


@router.get(
    "/{product_id}",
    response_model=ProductResponse,
    summary="Get product",
)
async def get_product(
    product_id: UUID,
    ctx: Tenant,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> ProductResponse:
    """
    Get a product by ID.
    """
    product_service = ProductService(session, ctx.tenant_id)

    try:
        product = await product_service.get_product(product_id)
        return ProductResponse(
            id=product.id,
            sku=product.sku,
            name=product.name,
            category=product.category,
            unit_cost=product.unit_cost,
            unit_price=product.unit_price,
            lead_time_days=product.lead_time_days,
            min_order_qty=product.min_order_qty,
            pack_size=product.pack_size,
            active=product.active,
            created_at=product.created_at,
        )
    except ProductError as e:
        if e.code == "product_not_found":
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=e.message,
            )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=e.message,
        )


@router.patch(
    "/{product_id}",
    response_model=ProductResponse,
    summary="Update product",
)
async def update_product(
    product_id: UUID,
    data: ProductUpdate,
    ctx: AnalystOrOwner,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> ProductResponse:
    """
    Update a product.

    Requires analyst or owner role.
    """
    product_service = ProductService(session, ctx.tenant_id)

    try:
        product = await product_service.update_product(
            product_id=product_id,
            name=data.name,
            category=data.category,
            unit_cost=data.unit_cost,
            unit_price=data.unit_price,
            lead_time_days=data.lead_time_days,
            min_order_qty=data.min_order_qty,
            pack_size=data.pack_size,
            active=data.active,
        )
        return ProductResponse(
            id=product.id,
            sku=product.sku,
            name=product.name,
            category=product.category,
            unit_cost=product.unit_cost,
            unit_price=product.unit_price,
            lead_time_days=product.lead_time_days,
            min_order_qty=product.min_order_qty,
            pack_size=product.pack_size,
            active=product.active,
            created_at=product.created_at,
        )
    except ProductError as e:
        if e.code == "product_not_found":
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=e.message,
            )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=e.message,
        )


@router.delete(
    "/{product_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Deactivate product",
)
async def deactivate_product(
    product_id: UUID,
    ctx: AnalystOrOwner,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> None:
    """
    Deactivate a product (soft delete).

    Requires analyst or owner role.
    """
    product_service = ProductService(session, ctx.tenant_id)

    try:
        await product_service.deactivate_product(product_id)
    except ProductError as e:
        if e.code == "product_not_found":
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=e.message,
            )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=e.message,
        )


@router.get(
    "/categories/",
    response_model=list[str],
    summary="List product categories",
)
async def list_categories(
    ctx: Tenant,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[str]:
    """
    List all distinct product categories.
    """
    product_service = ProductService(session, ctx.tenant_id)
    return await product_service.get_categories()
