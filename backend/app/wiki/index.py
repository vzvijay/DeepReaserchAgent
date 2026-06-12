import json
from pathlib import Path

from app.wiki.store import WikiPage


class WikiIndex:
    """Lightweight keyword catalog of all wiki pages stored as JSON + markdown."""

    def __init__(self, index_path: Path):
        self._path = Path(index_path)
        self._entries: dict[str, dict] = {}
        self._load()

    def _load(self) -> None:
        if not self._path.exists():
            return
        text = self._path.read_text()
        if "<!-- INDEX_JSON" in text:
            start = text.index("<!-- INDEX_JSON\n") + len("<!-- INDEX_JSON\n")
            end = text.index("\nINDEX_JSON -->")
            self._entries = json.loads(text[start:end])

    def _save(self) -> None:
        lines = ["# Intelligence Memory Index\n"]
        lines.append(f"*{len(self._entries)} pages tracked.*\n\n")
        for entry in self._entries.values():
            lines.append(f"- **[{entry['type']}]** `{entry['slug']}` — {entry['title']}\n")
        lines.append("\n<!-- INDEX_JSON\n")
        lines.append(json.dumps(self._entries, indent=2))
        lines.append("\nINDEX_JSON -->")
        self._path.write_text("".join(lines))

    def add(self, page: WikiPage) -> None:
        self._entries[page.slug] = {
            "slug": page.slug,
            "title": page.title,
            "type": page.type,
            "competitor": page.competitor,
            "market": page.market,
            "as_of_date": str(page.as_of_date),
            "confidence": page.confidence,
        }
        self._save()

    def search(self, query: str) -> list[dict]:
        q = query.lower()
        return [
            e
            for e in self._entries.values()
            if q in e["title"].lower()
            or q in e.get("competitor", "").lower()
            or q in e.get("market", "").lower()
        ]

    def all_entries(self) -> list[dict]:
        return list(self._entries.values())
