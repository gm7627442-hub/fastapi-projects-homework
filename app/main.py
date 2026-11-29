from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.cache import close_redis
from app.config import settings
from app.database import engine
from app.models import Base
from app.routers import auth, projects


@asynccontextmanager
async def lifespan(_: FastAPI):
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    yield
    await close_redis()
    await engine.dispose()


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="Async Projects CRUD API with JWT authentication and Redis caching.",
    lifespan=lifespan,
)
app.include_router(auth.router)
app.include_router(projects.router)


@app.get("/health", tags=["system"])
async def health() -> dict[str, str]:
    return {"status": "ok"}
