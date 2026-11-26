### `ARCHITECTURE.md`

```markdown
# Architecture

## 1. Contract-Driven Pipeline Design

`storyboard.json` is the single source of truth across all pipeline stages:

- **Schema Validation:** `pipeline/common.py` validates `storyboard.json` against `schema/storyboard.schema.json` before any stage executes, failing fast on missing fields, invalid shot counts (must be 8–12), or out-of-range durations (60–90s total target).
- **Stage Boundaries:** Each stage (`script_stage.py`, `narration_stage.py`, `keyframes_stage.py`, `shots_stage.py`, `music_stage.py`, `assemble_stage.py`) has a single responsibility and reads `storyboard.json` rather than hidden hardcoded prompts.

## 2. Deterministic Caching & Incremental Re-Runs

- Every cacheable unit (per-shot narration, reference sheet, per-shot keyframe, per-shot moving clip, music bed) computes a short SHA-256 hash (`compute_hash`) over its canonical input parameters (model name, prompt/text, style, seed, duration, `use_video` flag).
- Output files are written as `<id>_<hash>.<ext>` and mirrored to `<id>.<ext>` for downstream assembly.
- If you edit **one** shot's `narration_am`, `subtitle_en`, `image_prompt`, `motion_prompt`, or `seed` in `storyboard.json`, only that shot's hash changes—so re-running `make film` regenerates only the affected shot and re-assembles the final videos.

## 3. Retries, Timeouts & Graceful Degradation

- **Transient Retries & Fallbacks:** API calls use bounded retries with backoff (`run_with_retry`) and explicit timeouts/model fallbacks in `narration_stage.py` (`gemini-3.8-flash-tts` -> `gemini-3.8-flash-lite-tts`).
- **GPU Notebook Resilience:** When hosted GPU notebooks (such as Kaggle or Google Colab) hang during loading or hit RAM limits during video synthesis, `shots_stage.py` smoothly falls back to deterministic FFmpeg `zoompan` clips for ungenerated shots while preserving any pre-generated clips matching their input hash.
- **Audio Normalization & Ducking:** `assemble_stage.py` normalizes audio formats (`48000 Hz`, stereo) before `sidechaincompress` ducking and `loudnorm` (`-14 LUFS`, `TP=-1.0`) so mono/stereo mismatches do not break filtergraphs.

## 4. Telemetry (`runs.jsonl`)

Every model/assembly invocation appends one JSON line to `runs.jsonl` recording `timestamp`, `stage`, `provider`, `model`, `params`, `seed`, `latency_sec`, `gpu_seconds`, `estimated_cost_usd`, `status`, `output_path`, and `notes`.
```
