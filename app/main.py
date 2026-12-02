from fastapi import FastAPI
import asyncio
from app.core.database import Base, engine
Base.metadata.create_all

app = FastAPI(
    title="Uniflow",
    description="A unified API for GitHub and GitLab integrations.",
    version="1.0.0",
)


@app.get("/")
def root():
    return {"message": "Welcome to Uniflow"}