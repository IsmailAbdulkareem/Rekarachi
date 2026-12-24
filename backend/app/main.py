from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .settings import load_settings

settings = load_settings()
app = FastAPI()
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
