# Gemini 3.8 Flash TTS per shot

import os
import time
import wave
from pathlib import Path
from dotenv import load_dotenv
from google import genai
from google.genai import types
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


def run_narration(voice_name: str = "Aoede", model_name: str = "gemini-3.8-flash-tts") -> None:
    sb = load_and_validate_storyboard()
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    NAR_DIR.mkdir(parents=True, exist_ok=True)
    lang = sb["narration_language"]  # "am"

    for shot in sb["shots"]:
        payload = {
            "model": model_name,
            "voice": voice_name,
            "language": lang,
            "text": shot["narration_am"],
            "style": shot.get("narration_style", "warm, calm, unhurried"),
        }
        h = compute_hash(payload)
        out_wav = NAR_DIR / f"{shot['id']}_{h}.wav"
        latest_link = NAR_DIR / f"{shot['id']}.wav"

        if out_wav.exists():
            latest_link.write_bytes(out_wav.read_bytes())
            continue

        prompt_text = (
            f"Read the following Amharic narration naturally with a {payload['style']} tone. "
            f"Do not translate or add extra words:\n{payload['text']}"
        )
        t0 = time.perf_counter()

        def _call():
            return client.models.generate_content(
                model=model_name,
                contents=prompt_text,
                config=types.GenerateContentConfig(
                    response_modalities=["AUDIO"],
                    speech_config=types.SpeechConfig(
                        voice_config=types.VoiceConfig(
                            prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=voice_name)
                        )
                    ),
                ),
            )

        resp = run_with_retry(_call)
        latency = time.perf_counter() - t0
        pcm_data = resp.candidates[0].content.parts[0].inline_data.data
        save_pcm_as_wav(pcm_data, out_wav)
        latest_link.write_bytes(out_wav.read_bytes())

        log_model_call(
            stage="narration",
            model=model_name,
            provider="gemini_api",
            params={"shot_id": shot["id"], "voice": voice_name, "language": lang, "hash": h},
            seed=None,
            latency_sec=latency,
            status="ok",
            output_path=str(out_wav),
        )