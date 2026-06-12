from fastapi import APIRouter, HTTPException

from app.config import settings
from app.wiki.index import WikiIndex

router = APIRouter(prefix="/api/wiki")


@router.get("")
def list_wiki_pages():
    index = WikiIndex(settings.index_path)
    return {"pages": index.all_entries()}


@router.get("/{page_path:path}")
def get_wiki_page(page_path: str):
    parts = page_path.split("/", 1)
    if len(parts) != 2:
        raise HTTPException(status_code=400, detail="page_path must be type/slug")
    page_type, slug = parts
    from app.wiki.store import WikiStore

    store = WikiStore(settings.wiki_dir)
    page = store.read(page_type, slug)
    if not page:
        raise HTTPException(status_code=404, detail="Page not found")
    return {
        "slug": page.slug,
        "title": page.title,
        "type": page.type,
        "competitor": page.competitor,
        "as_of_date": str(page.as_of_date),
        "confidence": page.confidence,
        "source_ids": page.source_ids,
        "superseded_by": page.superseded_by,
        "contradicts": page.contradicts,
        "body": page.body,
        "status": page.status,
    }
