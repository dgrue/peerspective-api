from typing import Generator
from sqlalchemy.orm import sessionmaker, Session
from .engine import engine

SessionLocal = sessionmaker(
    bind=engine, 
    autoflush=False, 
    autocommit=False, 
    future=True
)

def get_session() -> Generator[Session, None, None]:
    """
    FastAPI dependency: yields a DB session and always closes it.
    Usage: def route(db: Session = Depends(get_session)):
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db() -> None:
    from .models import Base
    Base.metadata.create_all(bind=engine)

def rebind_engine(new_engine) -> None:
    global SessionLocal
    SessionLocal.configure(bind=new_engine)