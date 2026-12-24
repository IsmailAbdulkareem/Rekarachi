from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from psycopg import DataError, OperationalError
from psycopg_pool import PoolTimeout

from .auth.management import AuthError
from .errors import ApiError
from .routers import accounts, listings, photos, reports
from .settings import load_settings

settings = load_settings()
app = FastAPI()


@app.exception_handler(AuthError)
async def auth_error(request: Request, exc: AuthError) -> JSONResponse:
    code, message = {
        401: ("invalid_session", "Please sign in again."),
        403: ("access_denied", "Management access is required."),
        503: ("auth_unavailable", "Unable to verify your session. Try again."),
    }[exc.status]
    return JSONResponse(
        {"code": code, "message": message},
        status_code=exc.status,
        headers={"Cache-Control": "private, no-store"},
    )


def error_response(status: int, code: str, message: str, field: str | None = None) -> JSONResponse:
    body = {"code": code, "message": message, **({"field": field} if field else {})}
    return JSONResponse(body, status_code=status)


@app.exception_handler(ApiError)
async def api_error(request: Request, exc: ApiError) -> JSONResponse:
    return error_response(exc.status, exc.code, exc.message, exc.field)


@app.exception_handler(RequestValidationError)
async def invalid_request(request: Request, exc: RequestValidationError) -> JSONResponse:
    # Name the field only. Never echo submitted values.
    error = exc.errors()[0]
    return error_response(422, "invalid_data", f"Check this value: {error['msg']}.", str(error["loc"][-1]))


@app.exception_handler(DataError)
async def unstorable_value(request: Request, exc: DataError) -> JSONResponse:
    return error_response(422, "invalid_data", "A value contains unsupported characters or is out of range.")


@app.exception_handler(OperationalError)
@app.exception_handler(PoolTimeout)
async def database_unavailable(request: Request, exc: Exception) -> JSONResponse:
    return error_response(503, "database_unavailable", "The service is temporarily unavailable. Try again.")


@app.middleware("http")
async def no_store(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("Cache-Control", "private, no-store")
    return response


for module in (accounts, photos, reports, listings):
    app.include_router(module.router, prefix="/v1")


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type", "Idempotency-Key"],
)


@app.get("/health")
async def health() -> dict[str, str]:
    """Report process liveness independently of database readiness."""
    return {"status": "ok"}
