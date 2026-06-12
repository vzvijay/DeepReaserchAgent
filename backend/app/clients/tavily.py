import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

from tavily import TavilyClient as _TavilySDK


@dataclass
class TavilyResult:
    url: str
    title: str
    content: str


class TavilyClient:
    def __init__(self, api_key: str, cache_dir: Path):
        self._client = _TavilySDK(api_key=api_key)
        self._cache_dir = Path(cache_dir)
        self._cache_dir.mkdir(parents=True, exist_ok=True)

    def _cache_key(self, query: str) -> str:
        return hashlib.sha256(query.strip().lower().encode()).hexdigest()[:16]

    def _cache_path(self, query: str) -> Path:
        return self._cache_dir / f"{self._cache_key(query)}.json"

    def search(self, query: str, max_results: int = 8) -> list[TavilyResult]:
        cache_path = self._cache_path(query)
        if cache_path.exists():
            raw = json.loads(cache_path.read_text())
            return [TavilyResult(**r) for r in raw]

        response = self._client.search(query, max_results=max_results)
        results = [
            TavilyResult(
                url=r["url"],
                title=r.get("title", ""),
                content=r.get("content", ""),
            )
            for r in response.get("results", [])
        ]
        cache_path.write_text(json.dumps([vars(r) for r in results]))
        return results
