import subprocess
import uuid
from pathlib import Path

from .config import settings
from .storage import ASSETS, OUTPUTS, read_json
from .models import RenderRequest


def _run(args):
    p = subprocess.run(args, capture_output=True, text=True, timeout=3600)
    if p.returncode:
        raise RuntimeError((p.stderr or p.stdout)[-3000:])
    return p


def _escape_filter_path(path: Path) -> str:
    """Escape a filesystem path for use inside an FFmpeg filter option."""
    value = str(path.resolve())
    value = value.replace("\\", r"\\")
    value = value.replace(":", r"\:")
    value = value.replace("'", r"\'")
    value = value.replace(",", r"\,")
    value = value.replace("[", r"\[")
    value = value.replace("]", r"\]")
    return value


def render_project(req: RenderRequest):
    files = []

    for asset_id in req.asset_ids:
        meta = read_json(ASSETS, asset_id)
        if not meta:
            raise ValueError(f"Unknown asset id: {asset_id}")

        path = ASSETS / meta["filename"]
        if not path.exists():
            raise ValueError(f"Asset file missing: {asset_id}")

        if meta.get("media_type") != "video":
            raise ValueError(
                "This first renderer accepts video clips only. "
                "Image-to-video and mixed timelines are a later milestone."
            )

        files.append(path)

    dimensions = {
        "9:16": "720:1280",
        "16:9": "1280:720",
        "1:1": "720:720"
    }

    w, h = dimensions[req.aspect_ratio].split(":")
    normalized = []
    temporary_files = []

    try:
        for i, src in enumerate(files):
            tmp = OUTPUTS / f"norm-{uuid.uuid4().hex}-{i}.mp4"
            temporary_files.append(tmp)

            vf = (
                f"scale={w}:{h}:force_original_aspect_ratio=decrease,"
                f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,fps=30,format=yuv420p"
            )

            _run([
                settings.ffmpeg_bin,
                "-y",
                "-i", str(src),
                "-an",
                "-vf", vf,
                "-c:v", "libx264",
                "-preset", "veryfast",
                "-crf", "23",
                str(tmp)
            ])

            normalized.append(tmp)

        concat = OUTPUTS / f"concat-{uuid.uuid4().hex}.txt"
        temporary_files.append(concat)

        concat.write_text(
            "".join(f"file '{p.as_posix()}'\n" for p in normalized),
            encoding="utf-8"
        )

        base = OUTPUTS / f"base-{uuid.uuid4().hex}.mp4"
        temporary_files.append(base)

        _run([
            settings.ffmpeg_bin,
            "-y",
            "-f", "concat",
            "-safe", "0",
            "-i", str(concat),
            "-c", "copy",
            str(base)
        ])

        out = OUTPUTS / (
            Path(req.output_name).stem[:60]
            + "-"
            + uuid.uuid4().hex[:8]
            + ".mp4"
        )

        inputs = ["-i", str(base)]

        if req.narration_file:
            narration = Path(req.narration_file)
            if not narration.exists():
                raise ValueError("Narration file not found.")
            inputs += ["-i", str(narration)]

        if req.music_file:
            music = Path(req.music_file)
            if not music.exists():
                raise ValueError("Music file not found.")
            inputs += ["-i", str(music)]

        filters = []
        maps = []

        if req.subtitles_file:
            subtitles = Path(req.subtitles_file)

            if not subtitles.exists():
                raise ValueError("Subtitle file not found.")

            escaped = _escape_filter_path(subtitles)

            # High-contrast, readable subtitles; centered horizontally near bottom.
            style = (
                "FontName=DejaVu Sans,FontSize=34,"
                "PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,"
                "BorderStyle=1,Outline=3,Shadow=1,Alignment=2,MarginV=48"
            )

            filters.append(
                f"[0:v]subtitles='{escaped}':force_style='{style}'[vout]"
            )

            maps += ["-map", "[vout]"]
        else:
            maps += ["-map", "0:v:0"]

        if req.narration_file and req.music_file:
            filters.append(
                f"[1:a]volume=1.0[n];"
                f"[2:a]volume={req.music_volume}[m];"
                f"[n][m]amix=inputs=2:duration=first:dropout_transition=2[aout]"
            )

            maps += ["-map", "[aout]"]

        elif req.narration_file:
            maps += ["-map", "1:a:0"]

        elif req.music_file:
            filters.append(
                f"[1:a]volume={req.music_volume}[aout]"
            )

            maps += ["-map", "[aout]"]

        cmd = [settings.ffmpeg_bin, "-y"] + inputs

        if filters:
            cmd += ["-filter_complex", ";".join(filters)]

        cmd += maps + [
            "-c:v", "libx264",
            "-preset", "veryfast",
            "-crf", "23",
            "-c:a", "aac",
            "-movflags", "+faststart",
            str(out)
        ]

        _run(cmd)

        return {
            "file": out.name,
            "path": str(out),
            "bytes": out.stat().st_size,
            "download_path": f"/api/v1/files/{out.name}"
        }

    finally:
        for path in temporary_files:
            path.unlink(missing_ok=True)
