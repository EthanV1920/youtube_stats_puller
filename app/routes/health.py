from fastapi import APIRouter

from app.version import __version__

router = APIRouter(tags=["health"])


@router.get("/health")
def healthcheck() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/version")
def version() -> dict[str, str]:
    return {
        "name": "youtube-stats-puller",
        "version": __version__,
    }
