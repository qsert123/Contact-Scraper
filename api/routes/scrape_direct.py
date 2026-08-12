import json
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from concurrent.futures import ThreadPoolExecutor, as_completed

from database.db import get_db
from database.models import search_history_doc, supplier_contact_doc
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

    # 4. Save to MongoDB
    history = search_history_doc(query=req.query, result_count=len(rows))
    db.search_history.insert_one(history)

    if rows:
        contacts = [
            supplier_contact_doc(
                search_id=history["_id"],
                name=row["title"],
                link=row["link"],
                phones=row["Phones"],
                email=row["Email"],
            )
            for row in rows
        ]
        db.supplier_contacts.insert_many(contacts)

    return {"results": rows, "count": len(rows), "search_id": history["_id"]}


# ──────────────────────────────────────────────
#  GET /direct/history  — list all past searches
# ──────────────────────────────────────────────
@router.get("/history")
def get_history(limit: int = 50, db=Depends(get_db)):
    rows = (
        db.search_history
        .find({}, {"query": 1, "result_count": 1})
        .sort("created_at", -1)
        .limit(limit)
    )
    return [
        {
            "id":           h["_id"],
            "query":        h["query"],
            "result_count": h.get("result_count", 0),
        }
        for h in rows
    ]


# ──────────────────────────────────────────────
#  GET /direct/history/{id}  — results for one search
# ──────────────────────────────────────────────
@router.get("/history/{search_id}")
def get_history_results(search_id: str, db=Depends(get_db)):
    history = db.search_history.find_one({"_id": search_id})
    if not history:
        raise HTTPException(status_code=404, detail="Search not found")

    contacts = db.supplier_contacts.find({"search_id": search_id})
    return {
        "id": history["_id"],
        "query": history["query"],
        "result_count": history.get("result_count", 0),
        "results": [
            {
                "title":  c.get("name"),
                "link":   c.get("link"),
                "Phones": c.get("phones"),
                "Email":  c.get("email"),
            }
            for c in contacts
        ],
    }
