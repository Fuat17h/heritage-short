# Wan 2.2 TI2V-5B integration / Kaggle runner / FFmpeg Ken Burns fallback

import subprocess
import time
from pathlib import Path
from pipeline.common import OUTPUTS_DIR, compute_hash, load_and_validate_storyboard, log_model_call

KF_DIR = OUTPUTS_DIR / "keyframes"
SHOTS_DIR = OUTPUTS_DIR / "shots"


def ken_burns_clip(image_path: Path, out_mp4: Path, duration_sec: float, fps: int = 24) -> float:
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    total_frames = max(1, int(duration_sec * fps))
    vf = (
        f"scale=1280:720:force_original_aspect_ratio=decrease,"
        f"pad=1280:720:(ow-iw)/2:(oh-ih)/2,"
        f"zoompan=z='min(zoom+0.0008,1.15)':d={total_frames}:s=1280x720:fps={fps},"
        f"format=yuv420p"
    )
    cmd = [
        "ffmpeg", "-y", "-loop", "1", "-i", str(image_path),
        "-vf", vf, "-t", str(duration_sec), "-c:v", "libx264", "-pix_fmt", "yuv420p",
        str(out_mp4),
    ]
    t0 = time.perf_counter()
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return time.perf_counter() - t0


def run_shots() -> None:
    sb = load_and_validate_storyboard()
    SHOTS_DIR.mkdir(parents=True, exist_ok=True)

    for shot in sb["shots"]:
        payload = {
            "shot_id": shot["id"],
            "duration_sec": shot["duration_sec"],
            "motion_prompt": shot["motion_prompt"],
            "use_video": shot.get("use_video", True),
            "seed": shot["seed"],
        }
        h = compute_hash(payload)
        kf_path = KF_DIR / f"{shot['id']}.png"
        wan_clip = SHOTS_DIR / f"{shot['id']}_wan22_{h}.mp4"
        out_mp4 = SHOTS_DIR / f"{shot['id']}_{h}.mp4"
        latest_mp4 = SHOTS_DIR / f"{shot['id']}.mp4"

        if out_mp4.exists():
            latest_mp4.write_bytes(out_mp4.read_bytes())
            continue

        # If you downloaded a Wan 2.2 clip from Kaggle for this hash, normalize/use it
        if wan_clip.exists():
            out_mp4.write_bytes(wan_clip.read_bytes())
            latest_mp4.write_bytes(out_mp4.read_bytes())
            log_model_call(
                stage="shots",
                model="Wan2.2-TI2V-5B",
                provider="kaggle_t4",
                params={"shot_id": shot["id"], "hash": h},
                seed=shot["seed"],
                latency_sec=0.0,
                status="cached_wan_import",
                output_path=str(out_mp4),
            )
            continue

        # Fallback: Ken Burns motion over keyframe via FFmpeg
        elapsed = ken_burns_clip(kf_path, out_mp4, float(shot["duration_sec"]))
        latest_mp4.write_bytes(out_mp4.read_bytes())
        log_model_call(
            stage="shots",
            model="ffmpeg-zoompan-fallback",
            provider="local_ffmpeg",
            params={"shot_id": shot["id"], "duration_sec": shot["duration_sec"], "hash": h},
            seed=shot["seed"],
            latency_sec=elapsed,
            status="ok",
            output_path=str(out_mp4),
            notes="Used Ken Burns fallback where Wan 2.2 clip was not generated/imported",
        )