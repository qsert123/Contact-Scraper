import uuid
from datetime import datetime
from sqlalchemy import Column, String, Integer, Text, DateTime
from .db import Base


def new_uuid():
    return str(uuid.uuid4())


class SearchHistory(Base):
    __tablename__ = "search_history"

    id           = Column(String(36),  primary_key=True, default=new_uuid)
    query        = Column(String(255), nullable=False)
    result_count = Column(Integer,     default=0)
    created_at   = Column(DateTime,    default=datetime.utcnow)


class ScrapedContact(Base):
    __tablename__ = "scraped_contacts"

    id         = Column(String(36),  primary_key=True, default=new_uuid)
    search_id  = Column(String(36),  nullable=False, index=True)   # FK → search_history.id
    name       = Column(String(255), nullable=True)
    link       = Column(String(500), nullable=True)
    phones     = Column(Text,        nullable=True)   # JSON string e.g. '["9876543210"]'
    email      = Column(Text,        nullable=True)   # JSON string e.g. '["a@b.com"]'
    created_at = Column(DateTime,    default=datetime.utcnow)