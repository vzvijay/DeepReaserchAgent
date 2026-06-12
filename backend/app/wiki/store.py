from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Optional
import frontmatter


@dataclass
class WikiPage:
    slug: str
    title: str
    type: str          # competitor | market | move | trend | source | contradiction | gap | battlecard | scenario
    competitor: Optional[str]
    market: Optional[str]
    as_of_date: date
    confidence: float  # 0.0 – 1.0
    source_ids: list[str]
    superseded_by: Optional[str]
    contradicts: list[str]
    last_run: str
    body: str
    status: str = "draft"  # draft | reviewed


class WikiStore:
    def __init__(self, wiki_dir: Path):
        self.wiki_dir = Path(wiki_dir)
        self.wiki_dir.mkdir(parents=True, exist_ok=True)

    def _path(self, page_type: str, slug: str) -> Path:
        return self.wiki_dir / page_type / f"{slug}.md"

    def write(self, page: WikiPage) -> Path:
        dir_ = self.wiki_dir / page.type
        dir_.mkdir(parents=True, exist_ok=True)
        path = dir_ / f"{page.slug}.md"
        post = frontmatter.Post(
            page.body,
            title=page.title,
            type=page.type,
            competitor=page.competitor,
            market=page.market,
            as_of_date=str(page.as_of_date),
            confidence=page.confidence,
            source_ids=page.source_ids,
            superseded_by=page.superseded_by,
            contradicts=page.contradicts,
            last_run=page.last_run,
            status=page.status,
        )
        path.write_text(frontmatter.dumps(post))
        return path

    def read(self, page_type: str, slug: str) -> Optional[WikiPage]:
        path = self._path(page_type, slug)
        if not path.exists():
            return None
        post = frontmatter.load(str(path))
        m = post.metadata
        return WikiPage(
            slug=slug,
            title=m.get("title", slug),
            type=m.get("type", page_type),
            competitor=m.get("competitor"),
            market=m.get("market"),
            as_of_date=date.fromisoformat(str(m.get("as_of_date", "2000-01-01"))),
            confidence=float(m.get("confidence", 0.5)),
            source_ids=m.get("source_ids", []),
            superseded_by=m.get("superseded_by"),
            contradicts=m.get("contradicts", []),
            last_run=m.get("last_run", ""),
            body=post.content,
            status=m.get("status", "draft"),
        )

    def list_by_type(self, page_type: str) -> list[WikiPage]:
        dir_ = self.wiki_dir / page_type
        if not dir_.exists():
            return []
        return [
            self.read(page_type, p.stem)
            for p in dir_.glob("*.md")
            if self.read(page_type, p.stem) is not None
        ]

    def list_all(self) -> list[WikiPage]:
        pages = []
        for type_dir in self.wiki_dir.iterdir():
            if type_dir.is_dir():
                pages.extend(self.list_by_type(type_dir.name))
        return pages
