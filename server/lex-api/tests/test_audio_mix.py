
import subprocess
from pathlib import Path

from app.models import RenderRequest
from app.render import render_project
from app.storage import ASSETS, save_json


def run(args):
    result = subprocess.run(args, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr[-3000:]


def make_audio(path, frequency, duration=4):
    run([
        "ffmpeg", "-y",
        "-f", "lavfi",
        "-i", f"sine=frequency={frequency}:duration={duration}",
        "-c:a", "pcm_s16le",
        str(path)
    ])


def test_renderer_mixes_narration_and_background_music(tmp_path):
    video = tmp_path / "source.mp4"
    narration = tmp_path / "narration.wav"
    music = tmp_path / "music.wav"

    run([
        "ffmpeg", "-y",
        "-f", "lavfi", "-i",
        "color=c=black:s=1280x720:r=30:d=4",
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        str(video)
    ])

    make_audio(narration, 440)
    make_audio(music, 880)

    asset_id = "audio-mix-test-source"

    (ASSETS / video.name).write_bytes(video.read_bytes())

    save_json(
        ASSETS,
        {"filename": video.name, "media_type": "video"},
        name=asset_id
    )

    result = render_project(RenderRequest(
        project_id="audio-mix-test",
        asset_ids=[asset_id],
        output_name="audio-mix-test.mp4",
        aspect_ratio="16:9",
        narration_file=str(narration),
        music_file=str(music),
        music_volume=0.16
    ))

    output = Path(result["path"])
    assert output.exists() and output.stat().st_size > 0

    probe = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "stream=codec_type,codec_name",
            "-of", "json",
            str(output)
        ],
        capture_output=True,
        text=True
    )

    assert probe.returncode == 0, probe.stderr

    import json
    streams = json.loads(probe.stdout)["streams"]

    video_streams = [s for s in streams if s["codec_type"] == "video"]
    audio_streams = [s for s in streams if s["codec_type"] == "audio"]

    assert video_streams, "Output video stream is missing"
    assert audio_streams, "Mixed audio stream is missing"
    assert audio_streams[0]["codec_name"] == "aac"

    decoded = subprocess.run(
        [
            "ffmpeg", "-v", "error",
            "-i", str(output),
            "-map", "0:a:0",
            "-f", "null", "-"
        ],
        capture_output=True,
        text=True
    )

    assert decoded.returncode == 0, decoded.stderr
