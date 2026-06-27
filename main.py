from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from typing import List, Dict, Optional
import os

from sources import get_source, get_all_sources
from cache import Cache

app = FastAPI(
    title="Manga Reader API",
    description="Multi-source manga reader backend",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

cache = Cache()

STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")

@app.get("/")
def root():
    return {"message": "Manga Reader API", "sources": ["mangadex", "mangaclash", "aquareader", "mangaplaza"]}

@app.get("/app", response_class=HTMLResponse)
def serve_app():
    with open(os.path.join(STATIC_DIR, "index.html"), "r", encoding="utf-8") as f:
        return f.read()

@app.get("/manga")
def search_manga(
    q: Optional[str] = Query(None, description="Search query"),
    source: Optional[str] = Query(None, description="Filter by source"),
    limit: int = Query(20, ge=1, le=100)
) -> Dict:
    results = []
    sources = {source: get_source(source)} if source else get_all_sources()

    for src_name, src in sources.items():
        try:
            manga_list = src.search_manga(query=q or "", limit=limit)
            results.extend(manga_list)
        except Exception as e:
            results.append({
                "source": src_name,
                "error": str(e),
                "results": []
            })

    return {
        "query": q,
        "total": len(results),
        "results": results
    }

@app.get("/manga/{source}/{manga_id}")
def get_manga_details(source: str, manga_id: str) -> Dict:
    try:
        src = get_source(source)
        return src.get_manga_details(manga_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Source error: {str(e)}")

@app.get("/chapter/{source}/{chapter_id:path}")
def get_chapter_pages(source: str, chapter_id: str) -> Dict:
    try:
        src = get_source(source)
        return src.get_chapter_pages(chapter_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Source error: {str(e)}")

@app.get("/sources")
def list_sources():
    from config import ENABLED_SOURCES
    return {"sources": ENABLED_SOURCES}

@app.delete("/cache")
def clear_cache():
    cache.clear()
    return {"message": "Cache cleared"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
