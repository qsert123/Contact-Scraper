import uuid
from datetime import datetime


def new_uuid():
    return str(uuid.uuid4())


def search_history_doc(query: str, result_count: int = 0) -> dict:
    return {
        "_id": new_uuid(),
        "query": query,
        "result_count": result_count,
        "created_at": datetime.utcnow(),
    }


def supplier_contact_doc(
    search_id: str,
    name: str | None = None,
    link: str | None = None,
    phones: str | None = None,
    email: str | None = None,
) -> dict:
    return {
        "_id": new_uuid(),
        "search_id": search_id,
        "name": name,
        "link": link,
        "phones": phones,
        "email": email,
        "created_at": datetime.utcnow(),
    }
