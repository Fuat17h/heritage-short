# Gemini 3.8 Flash TTS per shot

import base64
import os
import time
import wave
from pathlib import Path
from dotenv import load_dotenv
from google import genai
from pipeline.common import OUTPUTS_DIR, compute_hash, load_and_validate_storyboard, log_model_call, run_with_retry

load_dotenv()
NAR_DIR = OUTPUTS_DIR / "narration"


def save_pcm_as_wav(pcm_bytes: bytes, wav_path: Path, sample_rate: int = 24000) -> None:
    wav_path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm_bytes)


def extract_audio_bytes(interaction) -> bytes:
    # Handle SDK convenience property or raw output blocks depending on SDK version
    if getattr(interaction, "output_audio", None) and getattr(interaction.output_audio, "data", None):
        data = interaction.output_audio.data
        return base64.b64decode(data) if isinstance(data, str) else bytes(data)

    for step in getattr(interaction, "steps", []) or []:
        for item in getattr(step, "content", []) or []:
            if getattr(item, "type", None) == "audio" and getattr(item, "data", None):
                d = item.data
                return base64.b64decode(d) if isinstance(d, str) else bytes(d)

    for out in getattr(interaction, "outputs", []) or []:
        if getattr(out, "type", None) == "audio" and getattr(out, "data", None):
            d = out.data
            return base64.b64decode(d) if isinstance(d, str) else bytes(d)

    raise RuntimeError(f"No audio payload found in interaction response: {interaction}")


def run_narration(voice_name: str = "Aoede", model_name: str = "gemini-3.8-flash-tts") -> None:
    sb = load_and_validate_storyboard()
    client = genai.Client(
        api_key=os.environ["GEMINI_API_KEY"],
        http_options={"api_version": "v1beta"},
    )
    NAR_DIR.mkdir(parents=True, exist_ok=True)
    lang = sb["narration_language"]  # "am"

    for shot in sb["shots"]:
        style = shot.get("narration_style", "warm, calm, unhurried")
        payload = {
            "api": "interactions_v1beta",
            "model": model_name,
            "voice": voice_name,
            "language": lang,
            "text": shot["narration_am"],
            "style": style,
        }
        h = compute_hash(payload)
        out_wav = NAR_DIR / f"{shot['id']}_{h}.wav"
        latest_link = NAR_DIR / f"{shot['id']}.wav"

        if out_wav.exists():
            latest_link.write_bytes(out_wav.read_bytes())
            continue

        content_item = {
            "type": "text",
            "text": shot["narration_am"],
            "annotations": [
                {
                    "type": "speech_metadata",
                    "style": f"{style}, speaking natural Amharic",
                }
            ],
        }

        t0 = time.perf_counter()

        def _call():
            return client.interactions.create(
                model=model_name,
                input=[
                    {
                        "type": "user_input",
                        "content": [content_item],
                    }
                ],
                response_format={"type": "audio"},
                generation_config={
                    "speech_config": [
                        {"voice": voice_name},
                    ]
                },
            )

        interaction = run_with_retry(_call)
        latency = time.perf_counter() - t0
        pcm_bytes = extract_audio_bytes(interaction)
        save_pcm_as_wav(pcm_bytes, out_wav)
        latest_link.write_bytes(out_wav.read_bytes())

        log_model_call(
            stage="narration",
            model=model_name,
            provider="gemini_interactions_api",
            params={"shot_id": shot["id"], "voice": voice_name, "language": lang, "hash": h},
            seed=None,
            latency_sec=latency,
            status="ok",
            output_path=str(out_wav),
        )