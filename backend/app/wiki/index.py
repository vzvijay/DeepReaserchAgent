import json
import re
from pathlib import Path

from app.wiki.store import WikiPage

STOPWORDS = frozenset(
    {
        "what",
        "is",
        "the",
        "a",
        "an",
        "in",
        "of",
        "for",
        "and",
        "or",
        "to",
        "how",
        "does",
        "do",
        "are",
        "was",
        "were",
        "be",
        "been",
        "with",
        "on",
        "at",
        "by",
        "from",
        "as",
        "it",
        "its",
        "this",
        "that",
        "these",
        "those",
        "give",
        "me",
        "my",
        "our",
        "your",
        "any",
        "all",
        "about",
        "updated",
        "flag",
        "anything",
        "changed",
    }
)


def _tokenize(text: str) -> list[str]:
    tokens = re.findall(r"[a-z0-9]+", text.lower())
    return [t for t in tokens if t not in STOPWORDS and (len(t) > 1 or t == "ai")]


def _token_matches(token: str, text: str) -> bool:
    text_lower = text.lower()
    if token == "ai":
        if re.search(r"\bai\b", text_lower) or "(ai)" in text_lower:
            return True
        return "artificial" in text_lower and "intelligence" in text_lower
    return token in text_lower


def _score_entry(query_tokens: list[str], entry: dict) -> float:
    if not query_tokens:
        return 0.0

    title = entry.get("title") or ""
    competitor = entry.get("competitor") or ""
    market = entry.get("market") or ""
    slug = entry.get("slug") or ""

    score = 0.0
    matched = 0
    for token in query_tokens:
        if _token_matches(token, title):
            score += 2.0
            matched += 1
        elif _token_matches(token, competitor):
            score += 1.0
            matched += 1
        elif _token_matches(token, market):
            score += 1.0
            matched += 1
        elif token in slug.lower():
            score += 1.0
            matched += 1

    if matched == len(query_tokens):
        score += 0.5
    return score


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

    def search(self, query: str, limit: int = 10) -> list[dict]:
        q = query.lower().strip()
        tokens = _tokenize(query)
        results: list[tuple[float, float, dict]] = []

        for entry in self._entries.values():
            score = 0.0
            title_lower = entry["title"].lower()
            competitor_lower = (entry.get("competitor") or "").lower()
            market_lower = (entry.get("market") or "").lower()

            if q and q in title_lower:
                score += 3.0
            if q and q in competitor_lower:
                score += 2.0
            if q and q in market_lower:
                score += 2.0

            token_score = _score_entry(tokens, entry)
            score = max(score, token_score)

            if score >= 1.0:
                results.append((score, float(entry.get("confidence") or 0), entry))

        results.sort(key=lambda x: (-x[0], -x[1]))
        return [entry for _, _, entry in results[:limit]]

    def search_for_question(self, question: str, limit: int = 5) -> list[dict]:
        return self.search(question, limit=limit)

    def all_entries(self) -> list[dict]:
        return list(self._entries.values())

    def known_slugs(self) -> set[str]:
        return set(self._entries.keys())
