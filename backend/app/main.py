from contextlib import asynccontextmanager
import logging
from typing import List, Optional
from fastapi import FastAPI, HTTPException, Response, status
from pydantic import BaseModel, Field

from app.config import settings
from app.database import (
    init_db_pool,
    close_db_pool,
    check_db_health,
    get_all_products,
    get_product_by_id,
    create_product,
)
from app.cache import (
    init_cache,
    close_cache,
    check_cache_health,
    get_cached_json,
    set_cached_json,
    invalidate_pattern,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("shoplite.api")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("Starting up ShopLite API service...")
    await init_db_pool()
    await init_cache()
    yield
    # Shutdown
    logger.info("Shutting down ShopLite API service...")
    await close_cache()
    await close_db_pool()


app = FastAPI(
    title="ShopLite API",
    version="1.0.0",
    description="Containerized ShopLite REST API backed by PostgreSQL and Redis",
    lifespan=lifespan,
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
)


class ProductCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    description: str = Field("", max_length=500)
    price_cents: int = Field(..., ge=0, description="Price in USD cents")
    stock: int = Field(..., ge=0, description="Available stock quantity")


class ProductOut(BaseModel):
    id: int
    name: str
    description: str
    price_cents: int
    stock: int
    created_at: Optional[str] = None


@app.get("/api/health", tags=["Health"])
async def health_check():
    """
    Composite health check verifying API, PostgreSQL, and Redis connectivity.
    Returns 200 when all dependencies are healthy, 503 when degraded.
    """
    db_ok = await check_db_health()
    redis_ok = await check_cache_health()

    status_str = "healthy" if (db_ok and redis_ok) else "degraded"
    payload = {
        "status": status_str,
        "database": "connected" if db_ok else "unreachable",
        "cache": "connected" if redis_ok else "unreachable",
    }

    if not (db_ok and redis_ok):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=payload,
        )
    return payload


@app.get("/api/info", tags=["System"])
async def system_info():
    """Returns runtime metadata without leaking credentials."""
    return {
        "service": "ShopLite Backend API",
        "version": "1.0.0",
        "cache_ttl": settings.cache_ttl_seconds,
        "port": settings.api_port,
    }


@app.get("/api/products", response_model=List[ProductOut], tags=["Products"])
async def list_products(response: Response):
    """
    List all products with Redis cache layer.
    Sets X-Cache header to HIT or MISS.
    """
    cache_key = "products:all"
    cached = await get_cached_json(cache_key)
    if cached is not None:
        response.headers["X-Cache"] = "HIT"
        return cached

    products = await get_all_products()
    await set_cached_json(cache_key, products, ttl=settings.cache_ttl_seconds)
    response.headers["X-Cache"] = "MISS"
    return products


@app.get("/api/products/{product_id}", response_model=ProductOut, tags=["Products"])
async def get_product(product_id: int, response: Response):
    """Get single product with Redis caching."""
    cache_key = f"products:{product_id}"
    cached = await get_cached_json(cache_key)
    if cached is not None:
        response.headers["X-Cache"] = "HIT"
        return cached

    product = await get_product_by_id(product_id)
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product with id {product_id} not found",
        )

    await set_cached_json(cache_key, product, ttl=settings.cache_ttl_seconds)
    response.headers["X-Cache"] = "MISS"
    return product


@app.post(
    "/api/products",
    response_model=ProductOut,
    status_code=status.HTTP_201_CREATED,
    tags=["Products"],
)
async def add_product(product: ProductCreate):
    """Create product and invalidate product cache."""
    new_product = await create_product(
        name=product.name,
        description=product.description,
        price_cents=product.price_cents,
        stock=product.stock,
    )
    # Invalidate cache
    await invalidate_pattern("products:*")
    return new_product
