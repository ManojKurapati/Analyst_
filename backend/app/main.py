from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import get_settings
from app.database import Base, engine
from app.middleware.cors import install_cors
from app.middleware.rate_limit import install_rate_limit
from app.middleware.security_headers import install_security_headers
from app.routers import analyse, auth, history, upload

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Dev convenience: ensure tables exist. Production uses Alembic migrations.
    if not settings.is_production:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()


app = FastAPI(
    title="DataPilot API",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs" if not settings.is_production else None,
    redoc_url="/redoc" if not settings.is_production else None,
    openapi_url="/openapi.json" if not settings.is_production else None,
)

install_security_headers(app)
install_rate_limit(app)
install_cors(app)

app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(upload.router, prefix="/api", tags=["upload"])
app.include_router(analyse.router, prefix="/api", tags=["analyse"])
app.include_router(history.router, prefix="/api", tags=["history"])


@app.get("/health", tags=["meta"])
async def health_check() -> dict:
    return {"status": "ok"}
