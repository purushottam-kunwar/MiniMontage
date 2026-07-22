from fastapi import Request

from app.services.video_service import VideoService


def get_video_service(request: Request) -> VideoService:
    """The single injection seam for the API layer.

    The concrete VideoService (and the repository behind it) is assembled once at
    startup and stored on ``app.state``. Routes depend only on this function, so
    tests can swap the whole stack with ``app.dependency_overrides``.
    """
    return request.app.state.video_service
