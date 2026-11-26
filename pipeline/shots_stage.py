# Wan 2.2 TI2V-5B integration / Kaggle runner / FFmpeg Ken Burns fallback

import argparse
import subprocess
import time
from pathlib import Path
from pipeline.common import OUTPUTS_DIR, compute_hash, load_and_validate_storyboard, log_model_call

KF_DIR = OUTPUTS_DIR / "keyframes"
SHOTS_DIR = OUTPUTS_DIR / "shots"


def shot_hash(shot: dict) -> str:
    return compute_hash({
        "shot_id": shot["id"],
        "duration_sec": shot["duration_sec"],
        "motion_prompt": shot["motion_prompt"],
        "use_video": shot.get("use_video", True),
        "seed": shot["seed"],
    })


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


def print_kaggle_manifest() -> None:
    sb = load_and_validate_storyboard()
    print("Shots marked use_video=true for Wan 2.2 TI2V-5B on Kaggle:")
    for shot in sb["shots"]:
        if shot.get("use_video", False):
            h = shot_hash(shot)
            print(f"  - {shot['id']}: input=outputs/keyframes/{shot['id']}.png | "
                  f"save_as=outputs/shots/{shot['id']}_wan22_{h}.mp4 | "
                  f"seed={shot['seed']} | motion='{shot['motion_prompt']}'")


def run_shots() -> None:
    sb = load_and_validate_storyboard()
    SHOTS_DIR.mkdir(parents=True, exist_ok=True)

    for shot in sb["shots"]:
        h = shot_hash(shot)
        kf_path = KF_DIR / f"{shot['id']}.png"
        wan_clip = SHOTS_DIR / f"{shot['id']}_wan22_{h}.mp4"
        out_mp4 = SHOTS_DIR / f"{shot['id']}_{h}.mp4"
        latest_mp4 = SHOTS_DIR / f"{shot['id']}.mp4"

        if out_mp4.exists():
            latest_mp4.write_bytes(out_mp4.read_bytes())
            continue

        if shot.get("use_video", False) and wan_clip.exists():
            # Trim/conform imported Wan 2.2 clip to exact storyboard shot duration
            t0 = time.perf_counter()
            subprocess.run(
                [
                    "ffmpeg", "-y", "-i", str(wan_clip),
                    "-t", str(shot["duration_sec"]),
                    "-vf", "scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720,fps=24,format=yuv420p",
                    "-c:v", "libx264", "-an", str(out_mp4),
                ],
                check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            latest_mp4.write_bytes(out_mp4.read_bytes())
            log_model_call(
                stage="shots",
                model="Wan2.2-TI2V-5B",
                provider="kaggle_t4",
                params={"shot_id": shot["id"], "hash": h},
                seed=shot["seed"],
                latency_sec=time.perf_counter() - t0,
                status="ok",
                output_path=str(out_mp4),
            )
            continue

        elapsed = ken_burns_clip(kf_path, out_mp4, float(shot["duration_sec"]))
        latest_mp4.write_bytes(out_mp4.read_bytes())
        reason = "planned_still_ken_burns" if not shot.get("use_video", False) else "fallback_ken_burns"
        log_model_call(
            stage="shots",
            model="ffmpeg-zoompan",
            provider="local_ffmpeg",
            params={"shot_id": shot["id"], "duration_sec": shot["duration_sec"], "hash": h, "mode": reason},
            seed=shot["seed"],
            latency_sec=elapsed,
            status="ok",
            output_path=str(out_mp4),
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--print-kaggle-manifest", action="store_true")
    args = parser.parse_args()
    if args.print_kaggle_manifest:
        print_kaggle_manifest()
    else:
        run_shots()