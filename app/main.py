from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.db.database import Base, engine, run_startup_migrations
from app.logging_config import configure_logging
from app.routes.captures import compat_router as capture_compat_router
from app.routes.captures import router as captures_router
from app.routes.health import router as health_router
from app.routes.sessions import router as sessions_router


@asynccontextmanager
async def lifespan(_: FastAPI):
    configure_logging()
    Base.metadata.create_all(bind=engine)
    run_startup_migrations()
    yield


app = FastAPI(title="YouTube Live Sponsor Stats", lifespan=lifespan)
app.include_router(health_router)
app.include_router(sessions_router)
app.include_router(captures_router)
app.include_router(capture_compat_router)
