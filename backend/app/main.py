from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .routers.api import router as api_router


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title="Medalytiq API",
        description="Prototype AI assistant for clinicians (not for clinical use).",
        version="0.1.0",
    )

    # Allow local frontend during development. Adjust origins as needed.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(api_router, prefix="/api")

    @app.get("/")
    async def root() -> dict[str, str]:
        """Landing endpoint to direct users to docs and health check."""
        return {"message": "Medalytiq API", "docs": "/docs", "health": "/api/health"}

    return app


app = create_app()
