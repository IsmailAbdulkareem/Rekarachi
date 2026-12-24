from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .auth.management import AuthError, require_management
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


@app.get("/v1/me", dependencies=[Depends(require_management)])
async def management_identity() -> JSONResponse:
    return JSONResponse({"role": "management"}, headers={"Cache-Control": "private, no-store"})


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_methods=["GET"],
    allow_headers=["Authorization", "Content-Type", "Idempotency-Key"],
)


@app.get("/health")
async def health() -> dict[str, str]:
    """Report process liveness independently of database readiness."""
    return {"status": "ok"}
