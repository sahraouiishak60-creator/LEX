
import subprocess
from pathlib import Path

from app.models import RenderRequest
from app.render import render_project
from app.storage import ASSETS, save_json


def run(args):
    result = subprocess.run(args, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr[-3000:]


def test_committed_renderer_burns_visible_subtitles(tmp_path):
    source = tmp_path / "source.mp4"
    subtitles = tmp_path / "captions.srt"
    frame = tmp_path / "rendered-frame.png"

    run([
        "ffmpeg", "-y", "-f", "lavfi", "-i",
        "color=c=black:s=1280x720:r=30:d=3",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", str(source)
    ])

    subtitles.write_text(
        "1\n00:00:00,000 --> 00:00:03,000\nLEX SUBTITLE VISIBLE\n",
        encoding="utf-8"
    )

    asset_id = "subtitle-visibility-source"
    asset_path = ASSETS / source.name
    asset_path.write_bytes(source.read_bytes())

    save_json(
        ASSETS,
        {"filename": source.name, "media_type": "video"},
        name=asset_id
    )

    result = render_project(RenderRequest(
        project_id="subtitle-visibility-check",
        asset_ids=[asset_id],
        output_name="subtitle-visibility-check.mp4",
        aspect_ratio="16:9",
        subtitles_file=str(subtitles)
    ))

    output = Path(result["path"])
    assert output.exists() and output.stat().st_size > 0

    run([
        "ffmpeg", "-y", "-ss", "1.0", "-i", str(output),
        "-frames:v", "1", str(frame)
    ])

    ocr = subprocess.run(
        ["tesseract", str(frame), "stdout"],
        capture_output=True,
        text=True
    )

    assert ocr.returncode == 0, ocr.stderr

    recognized = " ".join(ocr.stdout.upper().split())

    assert "LEX" in recognized and "SUBTITLE" in recognized, (
        f"OCR could not detect the burned-in subtitle. "
        f"OCR output: {ocr.stdout!r}"
    )
