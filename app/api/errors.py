import logging

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.domain.errors import (
    CaseNotFoundError,
    DuplicateCaseError,
    InvalidStateTransitionError,
    InvestigationFailedError,
    RuntimeNotImplementedError,
)

logger = logging.getLogger(__name__)


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(CaseNotFoundError)
    async def case_not_found_handler(request: Request, exc: CaseNotFoundError):
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={"detail": "resource not found"},
        )

    @app.exception_handler(DuplicateCaseError)
    async def duplicate_case_handler(request: Request, exc: DuplicateCaseError):
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content={"detail": "resource already exists"},
        )

    @app.exception_handler(InvalidStateTransitionError)
    async def invalid_transition_handler(
        request: Request, exc: InvalidStateTransitionError
    ):
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content={"detail": str(exc)},
        )

    @app.exception_handler(RuntimeNotImplementedError)
    async def runtime_not_ready_handler(
        request: Request, exc: RuntimeNotImplementedError
    ):
        return JSONResponse(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            content={"detail": "investigation runtime is not implemented yet"},
        )

    @app.exception_handler(InvestigationFailedError)
    async def investigation_failed_handler(
        request: Request, exc: InvestigationFailedError
    ):
        logger.exception("investigation failed")
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "investigation failed"},
        )

    @app.exception_handler(Exception)
    async def unhandled_error_handler(request: Request, exc: Exception):
        logger.exception("unhandled API error")
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "internal server error"},
        )
