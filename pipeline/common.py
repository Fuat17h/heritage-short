# Schema validation, hashing/caching, retries, runs.jsonl logger

import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable
import jsonschema

ROOT = Path(__file__).resolve().parent.parent
SCHEMA_PATH = ROOT / "schema" / "storyboard.schema.json"
STORYBOARD_PATH = ROOT / "storyboard.json"
RUNS_LOG_PATH = ROOT / "runs.jsonl"
OUTPUTS_DIR = ROOT / "outputs"


def load_and_validate_storyboard(path: Path = STORYBOARD_PATH) -> dict[str, Any]:
    storyboard = json.loads(path.read_text(encoding="utf-8"))
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    jsonschema.validate(instance=storyboard, schema=schema)
    return storyboard


def compute_hash(payload: dict[str, Any]) -> str:
    canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()[:16]


def run_with_retry(fn: Callable[[], Any], retries: int = 3, base_delay: float = 1.5) -> Any:
    last_err = None
    for attempt in range(1, retries + 1):
        try:
            return fn()
        except Exception as exc:
            last_err = exc
            if attempt == retries:
                break
            sleep_for = base_delay * (2 ** (attempt - 1))
            time.sleep(sleep_for)
    raise last_err


def log_model_call(
    stage: str,
    model: str,
    provider: str,
    params: dict[str, Any],
    seed: int | None,
    latency_sec: float,
    status: str,
    output_path: str | None = None,
    estimated_cost_usd: float = 0.0,
    gpu_seconds: float = 0.0,
    notes: str = "",
) -> None:
    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "stage": stage,
        "provider": provider,
        "model": model,
        "params": params,
        "seed": seed,
        "latency_sec": round(latency_sec, 3),
        "gpu_seconds": round(gpu_seconds, 2),
        "estimated_cost_usd": estimated_cost_usd,
        "status": status,
        "output_path": output_path,
        "notes": notes,
    }
    with RUNS_LOG_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")