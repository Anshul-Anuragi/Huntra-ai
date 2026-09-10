import logging
from typing import Dict
from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Health"])


@router.get(
    "/health",
    summary="System and Database Health Check",
    response_description="Returns system and database connectivity status",
)
async def health_check(db: AsyncSession = Depends(get_db)) -> Dict[str, str]:
    """Verify application liveness and database connectivity."""
    try:
        # Run lightweight ping query against PostgreSQL
        await db.execute(text("SELECT 1;"))
        return {
            "status": "ok",
            "database": "connected",
        }
    except Exception as exc:
        logger.error(f"Health check database connection failed: {exc}")
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "status": "degraded",
                "database": "disconnected",
            },
        )


@router.get(
    "/health/db",
    summary="Dedicated Database Health Check",
    response_description="Returns database connectivity status and ping result",
)
async def db_health_check(db: AsyncSession = Depends(get_db)) -> Dict[str, str]:
    """Verify database connectivity and responsiveness."""
    try:
        await db.execute(text("SELECT 1;"))
        return {
            "status": "ok",
            "database": "connected",
        }
    except Exception as exc:
        logger.error(f"Database health check failed: {exc}")
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "status": "degraded",
                "database": "disconnected",
            },
        )


