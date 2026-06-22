from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from database.init_db import create_tables
from api.routes.scrape_direct import router as direct_router

app = FastAPI(
    title="Contact Scraper",
    description="Search and scrape supplier/dealer contact info",
    version="2.0.0"
)

@app.on_event("startup")
def startup():
    create_tables()   

app.include_router(direct_router)
app.mount("/", StaticFiles(directory="static", html=True), name="ui")  # change this while you build a new frontend