import os
from pymongo import MongoClient
from dotenv import load_dotenv

current_dir = os.path.dirname(os.path.abspath(__file__))
root_dir = os.path.dirname(current_dir)
load_dotenv(os.path.join(root_dir, ".env"))

MONGODB_URI = os.getenv("MONGODB_URI")
MONGODB_DB = os.getenv("MONGODB_DB", "scraper")

if not MONGODB_URI:
    raise RuntimeError("MONGODB_URI is not set. Add it to .env")

client = MongoClient(MONGODB_URI)
db = client[MONGODB_DB]


def get_db():
    yield db
