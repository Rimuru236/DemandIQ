"""API route modules."""

from fastapi import APIRouter

from apps.api.app.api.routes import auth, health, tenants, products

api_router = APIRouter()

# Include all route modules
api_router.include_router(health.router, tags=["health"])
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(tenants.router, prefix="/tenants", tags=["tenants"])
api_router.include_router(products.router, prefix="/products", tags=["products"])
