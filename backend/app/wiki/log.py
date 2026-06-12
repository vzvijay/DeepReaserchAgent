import json
from datetime import datetime, timezone
from pathlib import Path


class WikiLog:
    """Append-only intelligence history."""

    def __init__(self, log_path: Path):
        self._path = Path(log_path)

    def append(self, run_id: str, action: str, detail: str) -> None:
        ts = datetime.now(timezone.utc).isoformat()
        entry = {"ts": ts, "run_id": run_id, "action": action, "detail": detail}
        with self._path.open("a") as f:
            f.write(f"## [{ts}] {action} | {run_id}\n{detail}\n<!-- {json.dumps(entry)} -->\n\n")

    def recent(self, n: int) -> list[dict]:
        if not self._path.exists():
            return []
        text = self._path.read_text()
        entries = []
        for line in text.splitlines():
            if line.startswith("<!-- {") and line.endswith(" -->"):
                payload = line[4:-4].strip()
                entries.append(json.loads(payload))
        return entries[-n:]
