from fastapi import FastAPI
from api import status_routes, upload_routes, ticket_routes, screen_routes
from fastapi.staticfiles import StaticFiles
from config import UPLOAD_DIR
import os
import logging

# Set global logging level to WARNING (or ERROR, CRITICAL, etc.)
logging.basicConfig(level=logging.WARNING)
logging.getLogger("[flaml.automl.logger").setLevel(logging.WARNING)


app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")
os.makedirs(UPLOAD_DIR, exist_ok=True)

app.include_router(screen_routes.router)
app.include_router(status_routes.router)
app.include_router(upload_routes.router)
app.include_router(ticket_routes.router)