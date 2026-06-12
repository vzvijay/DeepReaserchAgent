import io
import json
import zipfile

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from app.config import settings
from app.wiki.store import WikiStore

router = APIRouter(prefix="/api/export")


@router.get("/{run_id}")
def export_bundle(run_id: str):
    summary_path = settings.runs_dir / run_id / "summary.json"
    if not summary_path.exists():
        raise HTTPException(status_code=404, detail="Run not found or not complete")

    summary = json.loads(summary_path.read_text())

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        rp = settings.reports_dir / f"{run_id}.md"
        if rp.exists():
            zf.writestr(f"report/{run_id}.md", rp.read_text())

        zf.writestr("summary.json", json.dumps(summary, indent=2))

        events_path = settings.runs_dir / run_id / "events.jsonl"
        if events_path.exists():
            for line in events_path.read_text().splitlines():
                if not line.strip():
                    continue
                ev = json.loads(line)
                if ev.get("event") == "wiki.page_written":
                    path_str = ev["data"].get("path", "")
                    if "/" in path_str:
                        ptype, slug = path_str.split("/", 1)
                        store = WikiStore(settings.wiki_dir)
                        page = store.read(ptype, slug)
                        if page:
                            zf.writestr(
                                f"wiki/{ptype}/{slug}.md",
                                f"---\ntitle: {page.title}\nconfidence: {page.confidence}\n---\n\n{page.body}",
                            )

        zf.writestr(
            "events.jsonl",
            events_path.read_text() if events_path.exists() else "",
        )

    buf.seek(0)
    return StreamingResponse(
        buf,
        media_type="application/zip",
        headers={"Content-Disposition": f"attachment; filename={run_id}.zip"},
    )
