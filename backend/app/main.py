from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.export import router as export_router
from app.api.research import router as research_router
from app.api.wiki_routes import router as wiki_router

app = FastAPI(title="Multi-Agent Deep Researcher", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(research_router)
app.include_router(wiki_router)
app.include_router(export_router)


@app.get("/health")
def health():
    return {"status": "ok"}
