# Draft/refine storyboard via Gemini 3.8 Flash / Flash-Lite

import os
import time
from dotenv import load_dotenv
from google import genai
from pipeline.common import load_and_validate_storyboard, log_model_call, run_with_retry, STORYBOARD_PATH
import json

load_dotenv()


def refine_story_with_gemini(story_notes: str, model_name: str = "gemini-3.8-flash") -> dict:
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    sb = load_and_validate_storyboard()

    prompt = (
        "You are assisting with a 60-90 second short film storyboard. "
        "Update the shots and character_sheet description in this JSON using the family story notes below. "
        "Keep 8 to 12 shots, preserve existing IDs and seeds where unchanged, keep image_prompt visual and "
        "motion_prompt focused on camera/subject motion, and return ONLY valid JSON.\n\n"
        f"Family story notes:\n{story_notes}\n\nCurrent storyboard:\n{json.dumps(sb, ensure_ascii=False)}"
    )

    t0 = time.perf_counter()
    def _call():
        return client.models.generate_content(model=model_name, contents=prompt)

    resp = run_with_retry(_call)
    latency = time.perf_counter() - t0
    text = resp.text.strip().removeprefix("```json").removesuffix("```").strip()
    updated = json.loads(text)

    log_model_call(
        stage="script",
        model=model_name,
        provider="gemini_api",
        params={"notes_len": len(story_notes)},
        seed=None,
        latency_sec=latency,
        status="ok",
        output_path=str(STORYBOARD_PATH),
    )
    STORYBOARD_PATH.write_text(json.dumps(updated, indent=2, ensure_ascii=False), encoding="utf-8")
    return load_and_validate_storyboard()