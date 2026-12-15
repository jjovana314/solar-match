from fastapi import APIRouter

from app.api.routes import auth, health, projects, quotes, reference

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(projects.router)
api_router.include_router(quotes.router)
api_router.include_router(reference.router)
