from fastapi import APIRouter

from backend.app.api.v1 import metadata, quality

api_router = APIRouter()

# Include all API routes
api_router.include_router(metadata.router, prefix="/metadata", tags=["metadata"])
api_router.include_router(quality.router, prefix="/quality", tags=["quality"])
