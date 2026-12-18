from fastapi import FastAPI

from app import __version__
from app.core.config import get_settings
from app.schemas.api import HealthResponse


def create_app() -> FastAPI:
    app = FastAPI(
        title="FinTrust Fraud Investigation API",
        version=__version__,
        description="Human-governed AI-assisted dispute investigation system using synthetic data.",
    )

    @app.get("/health", response_model=HealthResponse)
    def health() -> HealthResponse:
        settings = get_settings()
        return HealthResponse(
            status="ok",
            version=__version__,
            llm_mode=settings.llm_mode,
        )

    return app


app = create_app()
