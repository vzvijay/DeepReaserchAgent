import json
from pathlib import Path
from typing import Optional


class CompetitorRegistry:
    def __init__(self, registry_path: Path):
        self._path = Path(registry_path)
        self._data: dict[str, dict] = {}
        self._alias_map: dict[str, str] = {}
        self._load()

    def _load(self) -> None:
        if not self._path.exists():
            return
        raw = json.loads(self._path.read_text())
        for entry in raw.get("competitors", []):
            cid = entry["id"]
            self._data[cid] = entry
            self._alias_map[entry["canonical"].lower()] = cid
            for alias in entry.get("aliases", []):
                self._alias_map[alias.lower()] = cid

    def resolve(self, name: str) -> Optional[str]:
        """Return the competitor id for name/alias, or None if unknown."""
        return self._alias_map.get(name.lower())

    def canonical_name(self, competitor_id: str) -> Optional[str]:
        entry = self._data.get(competitor_id)
        return entry["canonical"] if entry else None

    def all_ids(self) -> list[str]:
        return list(self._data.keys())
