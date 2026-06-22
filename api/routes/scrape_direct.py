import json
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from concurrent.futures import ThreadPoolExecutor, as_completed

from database.db import get_db
from database.models import SearchHistory, ScrapedContact
from collect_website.web_search import get_search_results
from data_extract.extract_js import ext_data

router = APIRouter(prefix="/direct", tags=["Direct"])


class DirectScrapeRequest(BaseModel):
    query: str
    max_pages: int = 10


# ──────────────────────────────────────────────
#  POST /direct/scrape  — run scrape + save to DB
# ──────────────────────────────────────────────
@router.post("/scrape")
def direct_scrape(req: DirectScrapeRequest, db=Depends(get_db)):
    # 1. Web search
    results = get_search_results(req.query)
    if not results:
        return {"results": [], "count": 0, "search_id": None}

    results = results[: req.max_pages]

    # 2. Parallel contact extraction
    def worker(i, url):
        phones, emails = ext_data(url)
        return i, phones, emails

    indexed = {}
    with ThreadPoolExecutor(max_workers=4) as executor:
        futures = {executor.submit(worker, i, r["link"]): i for i, r in enumerate(results)}
        for future in as_completed(futures):
            i, phones, emails = future.result()
            indexed[i] = (phones, emails)

    # 3. Build result rows
    rows = []
    for i, r in enumerate(results):
        phones, emails = indexed.get(i, ([], []))
        if not phones and not emails:
            continue
        rows.append({
            "title":  r.get("title", ""),
            "link":   r.get("link", ""),
            "Phones": json.dumps(phones),
            "Email":  json.dumps(emails),
        })

    # 4. Save to MySQL
    history = SearchHistory(query=req.query, result_count=len(rows))
    db.add(history)
    db.flush() 

    for row in rows:
        db.add(ScrapedContact(
            search_id = history.id,
            name      = row["title"],
            link      = row["link"],
            phones    = row["Phones"],
            email     = row["Email"],
        ))
    db.commit()
    db.refresh(history)

    return {"results": rows, "count": len(rows), "search_id": history.id}


# ──────────────────────────────────────────────
#  GET /direct/history  — list all past searches
# ──────────────────────────────────────────────
@router.get("/history")
def get_history(limit: int = 50, db=Depends(get_db)):
    rows = (
        db.query(SearchHistory)
        .order_by(SearchHistory.created_at.desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "id":           h.id,
            "query":        h.query,
            "result_count": h.result_count,
            "created_at":   h.created_at.isoformat() if h.created_at else None,
        }
        for h in rows
    ]


# ──────────────────────────────────────────────
#  GET /direct/history/{id}  — results for one search
# ──────────────────────────────────────────────
@router.get("/history/{search_id}")
def get_history_results(search_id: str, db=Depends(get_db)):
    history = db.query(SearchHistory).filter(SearchHistory.id == search_id).first()
    if not history:
        raise HTTPException(status_code=404, detail="Search not found")

    contacts = db.query(ScrapedContact).filter(ScrapedContact.search_id == search_id).all()
    return {
        "id":history.id,
        "query": history.query,
        "result_count":history.result_count,
        "created_at":history.created_at.isoformat() if history.created_at else None,
        "results": [
            {
                "title":  c.name,
                "link":   c.link,
                "Phones": c.phones,
                "Email":  c.email,
            }
            for c in contacts
        ],
    }
