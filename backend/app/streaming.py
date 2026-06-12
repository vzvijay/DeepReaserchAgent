import asyncio
import json
from pathlib import Path


def events_path(runs_dir: Path, run_id: str) -> Path:
    run_dir = runs_dir / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    return run_dir / "events.jsonl"


def append_event(runs_dir: Path, run_id: str, event: dict) -> None:
    path = events_path(runs_dir, run_id)
    with path.open("a") as f:
        f.write(json.dumps(event) + "\n")


def read_events(runs_dir: Path, run_id: str) -> list[dict]:
    path = events_path(runs_dir, run_id)
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


async def sse_generator(runs_dir: Path, run_id: str, poll_interval: float = 0.5):
    """Yield SSE-formatted strings, polling the event log until run completes."""
    seen = 0
    max_polls = 600
    for _ in range(max_polls):
        events = read_events(runs_dir, run_id)
        new_events = events[seen:]
        for event in new_events:
            yield f"data: {json.dumps(event)}\n\n"
            seen += 1
            if event.get("event") in ("report.completed", "run.error"):
                return
        await asyncio.sleep(poll_interval)
