from .db import db


def create_indexes():
    db.search_history.create_index("created_at")
    db.supplier_contacts.create_index("search_id")


if __name__ == "__main__":
    create_indexes()
