import os
from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from server import settings

def make_engine(url: str | None = None) -> Engine:
    db_url = url or settings.DATABASE_URL
    return create_engine(
        db_url, 
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=2,
        pool_recycle=1800,
        future=True
    )

engine: Engine = make_engine()