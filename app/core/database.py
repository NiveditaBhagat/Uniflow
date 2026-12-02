from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.ext.declarative import declarative_base

from app.core.config import DATABASE_URL

# Connection pool to PostgreSQL (async driver: asyncpg)
engine = create_async_engine(DATABASE_URL, echo=False)

# Factory that creates a session per request.
# expire_on_commit=False keeps objects usable after commit.
SessionLocal = async_sessionmaker(engine, expire_on_commit=False)


# All models (User, RefreshToken, Integration...) inherit from this
Base = declarative_base()


# FastAPI dependency: one session per request, closed automatically
async def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
       await db.close()