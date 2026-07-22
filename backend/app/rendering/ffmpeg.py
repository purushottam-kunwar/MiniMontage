import asyncio
import os
import shutil
import tempfile

from app.exceptions import RenderingFailedError
from app.models.project import Project
from app.models.script import Scene
from app.rendering.base import Renderer


class FFmpegRenderer(Renderer):
    """Renders a project to MP4 with ffmpeg — free, local, no keys.

    Pipeline: encode one clip per scene (still image over its narration audio),
    concatenate the clips, then burn the subtitles. Every clip is normalised to
    the same resolution, fps, and audio format so the concat step can stream-copy.
    Missing assets degrade gracefully: no image → black, no voice → silence.
    """

    def __init__(
        self,
        executable: str = "ffmpeg",
        width: int = 1280,
        height: int = 720,
        fps: int = 25,
    ) -> None:
        self._exe = executable
        self._w = width
        self._h = height
        self._fps = fps

    async def render(self, project: Project, output_path: str) -> None:
        workdir = tempfile.mkdtemp(prefix="minimontage-render-")
        try:
            clips = []
            for index, scene in enumerate(project.scenes):
                clip = os.path.join(workdir, f"scene_{index}.mp4")
                await self._render_scene(scene, clip)
                clips.append(clip)

            combined = os.path.join(workdir, "combined.mp4")
            await self._concat(clips, combined, workdir)

            if project.subtitle_path and os.path.exists(project.subtitle_path):
                await self._mux_subtitles(
                    combined, project.subtitle_path, output_path
                )
            else:
                shutil.move(combined, output_path)
        finally:
            shutil.rmtree(workdir, ignore_errors=True)

    async def _render_scene(self, scene: Scene, output: str) -> None:
        duration = (
            scene.voice.duration_seconds
            if scene.voice is not None
            else scene.duration_seconds
        )
        args = [self._exe, "-y"]

        if scene.asset is not None and os.path.exists(scene.asset.local_path):
            args += ["-loop", "1", "-t", f"{duration}", "-i", scene.asset.local_path]
        else:
            args += [
                "-f", "lavfi", "-t", f"{duration}",
                "-i", f"color=c=black:s={self._w}x{self._h}:r={self._fps}",
            ]

        if scene.voice is not None and os.path.exists(scene.voice.local_path):
            args += ["-i", scene.voice.local_path]
        else:
            args += ["-f", "lavfi", "-t", f"{duration}", "-i", "anullsrc=r=44100:cl=stereo"]

        video_filter = (
            f"scale={self._w}:{self._h}:force_original_aspect_ratio=decrease,"
            f"pad={self._w}:{self._h}:(ow-iw)/2:(oh-ih)/2,setsar=1,format=yuv420p"
        )
        args += [
            "-vf", video_filter,
            "-c:v", "libx264",
            "-c:a", "aac",
            "-ar", "44100",
            "-ac", "2",
            "-r", f"{self._fps}",
            "-shortest",
            output,
        ]
        await self._run(args)

    async def _concat(self, clips: list[str], output: str, workdir: str) -> None:
        list_file = os.path.join(workdir, "concat.txt")
        with open(list_file, "w", encoding="utf-8") as handle:
            for clip in clips:
                handle.write(f"file '{clip}'\n")
        await self._run(
            [self._exe, "-y", "-f", "concat", "-safe", "0", "-i", list_file,
             "-c", "copy", output]
        )

    async def _mux_subtitles(self, combined: str, srt_path: str, output: str) -> None:
        # Mux the .srt as a soft (selectable) subtitle track via mov_text. This
        # avoids the libass-only `subtitles` burn-in filter — not every ffmpeg
        # build ships libass — and soft subs are the more portable choice anyway.
        await self._run(
            [self._exe, "-y", "-i", combined, "-i", srt_path,
             "-c", "copy", "-c:s", "mov_text", output]
        )

    async def _run(self, args: list[str], cwd: str | None = None) -> None:
        process = await asyncio.create_subprocess_exec(
            *args,
            cwd=cwd,
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.PIPE,
        )
        _, stderr = await process.communicate()
        if process.returncode != 0:
            tail = stderr.decode(errors="replace")[-600:]
            raise RenderingFailedError(
                f"ffmpeg failed (rc={process.returncode}): {tail}"
            )
