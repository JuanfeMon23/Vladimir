"""`GET /api/v1/health`: sonda de salud para el healthcheck del contenedor.

Transversal (no pertenece a ningun modulo de negocio), por eso vive en el
nucleo. Sin autenticacion; solo hace un `SELECT 1`, independiente de los datos.
"""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.core.exceptions import DatabaseUnavailableError
from app.core.schemas import HealthRead, error_responses

health_router = APIRouter(tags=["health"])


async def check_database(session: AsyncSession) -> HealthRead:
    """Ida y vuelta minima a la BD; 503 si no responde."""
    try:
        await session.execute(text("SELECT 1"))
    except (SQLAlchemyError, OSError) as error:
        raise DatabaseUnavailableError(
            "La base de datos no está disponible",
            details={"reason": type(error).__name__},
        ) from error
    return HealthRead(status="ok", database="ok")


@health_router.get("/health", response_model=HealthRead, responses=error_responses(503))
async def get_health(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> HealthRead:
    return await check_database(session)
