import os

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse

from app.agent.agent import Agent
from app.api.deps import get_video_service
from app.exceptions import (
    MediaRetrievalError,
    NarrationError,
    ProjectNotFoundError,
    RenderError,
    ScriptGenerationError,
    SubtitleError,
)
from app.models.project import Project
from app.schemas.video import (
    CreateVideoRequest,
    CreateVideoResponse,
    ProjectResponse,
)
from app.services.video_service import VideoService

router = APIRouter()


def _to_response(project: Project) -> ProjectResponse:
    return ProjectResponse(
        project_id=project.id,
        prompt=project.prompt,
        status=project.status,
        created_at=project.created_at,
        title=project.title,
        scenes=project.scenes,
        subtitle_path=project.subtitle_path,
        video_path=project.video_path,
    )


@router.post(
    "/videos",
    response_model=CreateVideoResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_video(
    request: CreateVideoRequest,
    service: VideoService = Depends(get_video_service),
):
    project = await service.create_project(request.prompt)
    return CreateVideoResponse(
        project_id=project.id,
        status=project.status,
    )


@router.get(
    "/videos/{project_id}",
    response_model=ProjectResponse,
)
async def get_video(
    project_id: str,
    service: VideoService = Depends(get_video_service),
):
    project = await service.get_project(project_id)
    if project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found",
        )
    return _to_response(project)


@router.post(
    "/videos/{project_id}/script",
    response_model=ProjectResponse,
)
async def generate_script(
    project_id: str,
    service: VideoService = Depends(get_video_service),
):
    try:
        project = await service.generate_script(project_id)
    except ProjectNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found",
        )
    except ScriptGenerationError:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The language model failed to produce a valid script",
        )
    return _to_response(project)


@router.post(
    "/videos/{project_id}/media",
    response_model=ProjectResponse,
)
async def gather_media(
    project_id: str,
    service: VideoService = Depends(get_video_service),
):
    try:
        project = await service.gather_media(project_id)
    except ProjectNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found",
        )
    except MediaRetrievalError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        )
    return _to_response(project)


@router.post(
    "/videos/{project_id}/narration",
    response_model=ProjectResponse,
)
async def generate_narration(
    project_id: str,
    service: VideoService = Depends(get_video_service),
):
    try:
        project = await service.generate_narration(project_id)
    except ProjectNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found",
        )
    except NarrationError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        )
    return _to_response(project)


@router.post(
    "/videos/{project_id}/subtitles",
    response_model=ProjectResponse,
)
async def generate_subtitles(
    project_id: str,
    service: VideoService = Depends(get_video_service),
):
    try:
        project = await service.generate_subtitles(project_id)
    except ProjectNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found",
        )
    except SubtitleError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        )
    return _to_response(project)


@router.post(
    "/videos/{project_id}/render",
    response_model=ProjectResponse,
)
async def render_video(
    project_id: str,
    service: VideoService = Depends(get_video_service),
):
    try:
        project = await service.render(project_id)
    except ProjectNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found",
        )
    except RenderError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        )
    return _to_response(project)


@router.post(
    "/videos/{project_id}/generate",
    response_model=ProjectResponse,
)
async def generate_video(
    project_id: str,
    service: VideoService = Depends(get_video_service),
):
    """Run the entire pipeline (script → media → narration → subtitles → render)."""
    try:
        project = await service.generate(project_id)
    except ProjectNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found",
        )
    except ScriptGenerationError:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The language model failed to produce a valid script",
        )
    return _to_response(project)


@router.post(
    "/videos/{project_id}/agent",
    response_model=ProjectResponse,
)
async def run_agent(
    project_id: str,
    service: VideoService = Depends(get_video_service),
):
    """Drive the project to completion with the planning agent (resumable + retrying)."""
    try:
        project = await Agent(service).run(project_id)
    except ProjectNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found",
        )
    except ScriptGenerationError:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The language model failed to produce a valid script",
        )
    return _to_response(project)


@router.get("/videos/{project_id}/video")
async def download_video(
    project_id: str,
    service: VideoService = Depends(get_video_service),
):
    project = await service.get_project(project_id)
    if project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found",
        )
    if not project.video_path or not os.path.exists(project.video_path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No rendered video for this project yet",
        )
    return FileResponse(
        project.video_path,
        media_type="video/mp4",
        filename=f"{project.id}.mp4",
    )
