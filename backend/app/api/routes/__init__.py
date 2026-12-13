from fastapi import APIRouter

from app.api.routes.health import router as health_router
from app.api.routes.users import router as users_router
from app.api.routes.sources import router as sources_router
from app.api.routes.opportunities import router as opportunities_router
from app.api.routes.matching import router as matching_router
from app.api.routes.notifications import router as notifications_router
from app.api.routes.agent import router as agent_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(users_router)
api_router.include_router(sources_router)
api_router.include_router(opportunities_router)
api_router.include_router(matching_router)
api_router.include_router(notifications_router)
api_router.include_router(agent_router)

__all__ = ["api_router"]



