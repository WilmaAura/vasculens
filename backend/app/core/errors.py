"""Standard error classes and FastAPI exception handlers."""

from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.schemas.common import ErrorCode, ErrorDetail, ErrorEnvelope, MedicalDisclaimer


class VascuLensError(Exception):
    """Domain error mapped directly to the CONTRACTS.md standard error envelope."""

    def __init__(
        self,
        code: ErrorCode,
        message: str,
        status_code: int = 400,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details or {}


def _build_error_response(
    request: Request,
    code: ErrorCode,
    message: str,
    status_code: int,
    details: dict[str, Any] | None = None,
) -> JSONResponse:
    request_id = getattr(request.state, "request_id", None) or f"req-{uuid4().hex[:8]}"
    envelope = ErrorEnvelope(
        error=ErrorDetail(
            code=code,
            message=message,
            details=details or {},
            request_id=request_id,
            timestamp=datetime.now(UTC),
        ),
        medical_disclaimer=MedicalDisclaimer(),
    )
    return JSONResponse(
        status_code=status_code,
        content=envelope.model_dump(mode="json", by_alias=True),
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Register global exception handlers enforcing the standard error envelope."""

    @app.exception_handler(VascuLensError)
    async def handle_vasculens_error(request: Request, exc: VascuLensError) -> JSONResponse:
        return _build_error_response(
            request=request,
            code=exc.code,
            message=exc.message,
            status_code=exc.status_code,
            details=exc.details,
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return _build_error_response(
            request=request,
            code=ErrorCode.VALIDATION_ERROR,
            message="Input tidak memenuhi validasi skema atau rentang medis wajar.",
            status_code=422,
            details={"errors": exc.errors()},
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        return _build_error_response(
            request=request,
            code=ErrorCode.INTERNAL_SERVER_ERROR,
            message="Terjadi kesalahan internal pada server.",
            status_code=500,
            details={},
        )
