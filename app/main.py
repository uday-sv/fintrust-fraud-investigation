from contextlib import asynccontextmanager

from fastapi import FastAPI

from app import __version__
from app.api.errors import register_exception_handlers
from app.api.routes import audit, cases, health, review
from app.core.config import get_settings
from app.persistence.database import Database


def create_app() -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        settings = get_settings()
        database = Database(settings.app_db_path)
        database.initialize()
        app.state.database = database
        yield

    app = FastAPI(
        title="FinTrust Fraud Investigation API",
        version=__version__,
        description="Human-governed AI-assisted dispute investigation system using synthetic data.",
        lifespan=lifespan,
    )
    register_exception_handlers(app)
    app.include_router(health.router)
    app.include_router(cases.router)
    app.include_router(review.router)
    app.include_router(audit.router)
    return app


app = create_app()
