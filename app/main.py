from contextlib import asynccontextmanager

from fastapi import FastAPI
import app.models.users
from app.api.routes import auth_router, integration_router
from app.core.database import Base, engine

@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield

app = FastAPI(
     title="Uniflow",
     lifespan=lifespan, 
)




app.include_router(auth_router.router)
app.include_router(integration_router.router)