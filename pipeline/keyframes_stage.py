# Reference sheet + shot keyframes via Cloudflare Workers AI (FLUX)

import os
import time
from pathlib import Path
import requests
from dotenv import load_dotenv
from pipeline.common import OUTPUTS_DIR, compute_hash, load_and_validate_storyboard, log_model_call, run_with_retry

load_dotenv()
KF_DIR = OUTPUTS_DIR / "keyframes"


def generate_cf_image(prompt: str, seed: int, model: str = "@cf/black-forest-labs/flux-1-schnell") -> tuple[bytes, float]:
    account_id = os.environ["CLOUDFLARE_ACCOUNT_ID"]
    token = os.environ["CLOUDFLARE_API_TOKEN"]
    url = f"https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/run/{model}"
    headers = {"Authorization": f"Bearer {token}"}
    body = {"prompt": prompt, "seed": seed}

    t0 = time.perf_counter()
    def _post():
        r = requests.post(url, headers=headers, json=body, timeout=120)
        r.raise_for_status()
        data = r.json()
        import base64
        b64_img = data["result"]["image"]
        return base64.b64decode(b64_img)

    img_bytes = run_with_retry(_post)
    return img_bytes, time.perf_counter() - t0


def run_keyframes(model: str = "@cf/black-forest-labs/flux-1-schnell") -> None:
    sb = load_and_validate_storyboard()
    KF_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Character & Style Reference Sheet
    ref_payload = {
        "model": model,
        "character": sb["character_sheet"]["description"],
        "style": sb["style_block"],
        "seed": sb["character_sheet"]["seed"],
    }
    ref_hash = compute_hash(ref_payload)
    ref_file = KF_DIR / f"reference_sheet_{ref_hash}.png"
    ref_latest = KF_DIR / "reference_sheet.png"

    if not ref_file.exists():
        ref_prompt = (
            f"Character reference sheet showing front, three-quarter, and calm expression: "
            f"{sb['character_sheet']['description']}. {sb['style_block']}"
        )
        img_bytes, latency = generate_cf_image(ref_prompt, sb["character_sheet"]["seed"], model=model)
        ref_file.write_bytes(img_bytes)
        ref_latest.write_bytes(img_bytes)
        log_model_call(
            stage="keyframes",
            model=model,
            provider="cloudflare_workers_ai",
            params={"type": "reference_sheet", "hash": ref_hash},
            seed=sb["character_sheet"]["seed"],
            latency_sec=latency,
            status="ok",
            output_path=str(ref_file),
        )
    else:
        ref_latest.write_bytes(ref_file.read_bytes())

    # 2. Per-shot keyframes
    for shot in sb["shots"]:
        shot_payload = {
            "model": model,
            "ref_hash": ref_hash,
            "image_prompt": shot["image_prompt"],
            "style_block": sb["style_block"],
            "seed": shot["seed"],
        }
        h = compute_hash(shot_payload)
        out_png = KF_DIR / f"{shot['id']}_{h}.png"
        latest_png = KF_DIR / f"{shot['id']}.png"

        if out_png.exists():
            latest_png.write_bytes(out_png.read_bytes())
            continue

        full_prompt = (
            f"{shot['image_prompt']}. Consistent with character: {sb['character_sheet']['description']}. "
            f"{sb['style_block']}"
        )
        img_bytes, latency = generate_cf_image(full_prompt, shot["seed"], model=model)
        out_png.write_bytes(img_bytes)
        latest_png.write_bytes(img_bytes)

        log_model_call(
            stage="keyframes",
            model=model,
            provider="cloudflare_workers_ai",
            params={"shot_id": shot["id"], "hash": h},
            seed=shot["seed"],
            latency_sec=latency,
            status="ok",
            output_path=str(out_png),
        )