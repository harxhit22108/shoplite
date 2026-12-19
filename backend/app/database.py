import logging
from typing import Any, Dict, List, Optional
import asyncpg
from app.config import settings

logger = logging.getLogger(__name__)

pool: Optional[asyncpg.Pool] = None


async def init_db_pool() -> None:
    global pool
    logger.info("Initializing asyncpg connection pool...")
    pool = await asyncpg.create_pool(
        dsn=settings.database_url,
        min_size=2,
        max_size=10,
        command_timeout=10,
    )
    logger.info("Database pool established.")


async def close_db_pool() -> None:
    global pool
    if pool:
        logger.info("Closing database connection pool...")
        await pool.close()
        pool = None


async def check_db_health() -> bool:
    if not pool:
        return False
    try:
        async with pool.acquire() as conn:
            val = await conn.fetchval("SELECT 1")
            return val == 1
    except Exception as e:
        logger.error(f"Postgres health check failed: {e}")
        return False


async def get_all_products() -> List[Dict[str, Any]]:
    if not pool:
        raise RuntimeError("Database pool is not initialized")
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            "SELECT id, name, description, price_cents, stock, created_at FROM products ORDER BY id ASC"
        )
        return [
            {
                "id": r["id"],
                "name": r["name"],
                "description": r["description"],
                "price_cents": r["price_cents"],
                "stock": r["stock"],
                "created_at": r["created_at"].isoformat() if r["created_at"] else None,
            }
            for r in rows
        ]


async def get_product_by_id(product_id: int) -> Optional[Dict[str, Any]]:
    if not pool:
        raise RuntimeError("Database pool is not initialized")
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            "SELECT id, name, description, price_cents, stock, created_at FROM products WHERE id = $1",
            product_id,
        )
        if not row:
            return None
        return {
            "id": row["id"],
            "name": row["name"],
            "description": row["description"],
            "price_cents": row["price_cents"],
            "stock": row["stock"],
            "created_at": row["created_at"].isoformat() if row["created_at"] else None,
        }


async def create_product(name: str, description: str, price_cents: int, stock: int) -> Dict[str, Any]:
    if not pool:
        raise RuntimeError("Database pool is not initialized")
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            INSERT INTO products (name, description, price_cents, stock)
            VALUES ($1, $2, $3, $4)
            RETURNING id, name, description, price_cents, stock, created_at
            """,
            name,
            description,
            price_cents,
            stock,
        )
        return {
            "id": row["id"],
            "name": row["name"],
            "description": row["description"],
            "price_cents": row["price_cents"],
            "stock": row["stock"],
            "created_at": row["created_at"].isoformat() if row["created_at"] else None,
        }
