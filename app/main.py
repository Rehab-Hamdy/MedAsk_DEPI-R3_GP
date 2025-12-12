# Main FastAPI application
# app/main.py
from fastapi import FastAPI
from app.routers import upload

app = FastAPI(title="MedDocs Query")

app.include_router(upload.router)
