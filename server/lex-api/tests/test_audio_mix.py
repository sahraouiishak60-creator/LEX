
import re
import subprocess
from pathlib import Path

from app.models import RenderRequest
from app.render import render_project
from app.storage import ASSETS, save_json


def run(args):
    result = subprocess.run(args, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr[-3000:]
    return result


def make_audio(path, frequency, duration=4):
    run([
        "ffmpeg", "-y",
        "-f", "lavfi",
        "-i", f"sine=frequency={frequency}:duration={duration}",
        "-c:a", "pcm_s16le",
        str(path)
    ])


def measure_band_db(video_path, frequency):
    result = run([
        "ffmpeg", "-hide_banner",
        "-i", str(video_path),
        "-vn",
        "-af",
        f"bandpass=f={frequency}:width_type=h:width=100,volumedetect",
        "-f", "null", "-"
    ])

    match = re.search(
        r"mean_volume:\s*(-?inf|[-\d.]+)\s*dB",
        result.stderr
    )

    assert match, f"Could not measure audio near {frequency} Hz"

    value = match.group(1)
    return float("-inf") if value == "-inf" else float(value)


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

    asset_id = "audio-mix-quality-test-source"

    (ASSETS / video.name).write_bytes(video.read_bytes())

    save_json(
        ASSETS,
        {"filename": video.name, "media_type": "video"},
        name=asset_id
    )

    result = render_project(RenderRequest(
        project_id="audio-mix-quality-test",
        asset_ids=[asset_id],
        output_name="audio-mix-quality-test.mp4",
        aspect_ratio="16:9",
        narration_file=str(narration),
        music_file=str(music),
        music_volume=0.16
    ))

    output = Path(result["path"])
    assert output.exists() and output.stat().st_size > 0

    probe = run([
        "ffprobe", "-v", "error",
        "-show_entries", "stream=codec_type,codec_name",
        "-of", "json",
        str(output)
    ])

    import json
    streams = json.loads(probe.stdout)["streams"]

    audio_streams = [
        stream for stream in streams
        if stream["codec_type"] == "audio"
    ]

    assert audio_streams, "Audio stream is missing"
    assert audio_streams[0]["codec_name"] == "aac"

    narration_db = measure_band_db(output, 440)
    music_db = measure_band_db(output, 880)

    assert narration_db > -30, (
        f"Narration is too quiet: {narration_db} dB"
    )

    assert music_db > -50, (
        f"Background music is missing or too quiet: {music_db} dB"
    )

    assert narration_db - music_db >= 8, (
        "Narration should be at least 8 dB louder than background music. "
        f"Narration={narration_db} dB, Music={music_db} dB"
    )
