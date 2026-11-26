# ACE-Step 1.5 score generation & selection

import subprocess
import time
from pathlib import Path
from pipeline.common import OUTPUTS_DIR, compute_hash, load_and_validate_storyboard, log_model_call

MUSIC_DIR = OUTPUTS_DIR / "music"


def run_music() -> Path:
    sb = load_and_validate_storyboard()
    MUSIC_DIR.mkdir(parents=True, exist_ok=True)
    cues = sb.get("music_cues", [])
    total_dur = sum(s["duration_sec"] for s in sb["shots"]) + 3.0

    selected_score = MUSIC_DIR / "selected_score.wav"
    if selected_score.exists():
        return selected_score

    placeholder_hash = compute_hash({"cues": cues, "duration": total_dur, "type": "placeholder"})
    placeholder_wav = MUSIC_DIR / f"placeholder_{placeholder_hash}.wav"
    if not placeholder_wav.exists():
        t0 = time.perf_counter()
        # Quiet warm sine/filtered ambient placeholder for radio cut testing
        cmd = [
            "ffmpeg", "-y", "-f", "lavfi", "-i", f"sine=frequency=220:duration={total_dur}",
            "-af", "lowpass=f=450,volume=0.04", str(placeholder_wav),
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        log_model_call(
            stage="music",
            model="ffmpeg-placeholder-bed",
            provider="local_ffmpeg",
            params={"duration_sec": total_dur, "hash": placeholder_hash},
            seed=cues[0]["seed"] if cues else None,
            latency_sec=time.perf_counter() - t0,
            status="ok",
            output_path=str(placeholder_wav),
            notes="Placeholder music bed until ACE-Step 1.5 candidate is selected",
        )
    return placeholder_wav