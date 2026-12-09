import os
from datetime import datetime

from dotenv import load_dotenv
from sqlalchemy import Column, DateTime, Integer, JSON, String, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./agent_runs.db")
engine_options = {"connect_args": {"check_same_thread": False}} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, **engine_options)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class Run(Base):
    __tablename__ = "runs"

    id = Column(Integer, primary_key=True, index=True)
    prompt = Column(String, nullable=False)
    final_response = Column(String, nullable=False)
    tool_used = Column(String, nullable=False)
    success = Column(Integer, default=1)
    trace = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


def init_db():
    Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def save_run(db, prompt, final_response, tool_used, success, trace):
    run = Run(
        prompt=prompt,
        final_response=final_response,
        tool_used=tool_used,
        success=1 if success else 0,
        trace=trace,
    )
    db.add(run)
    db.commit()
    db.refresh(run)
    return run


def get_recent_runs(db, limit=20):
    return db.query(Run).order_by(Run.created_at.desc()).limit(limit).all()


def get_run_by_id(db, run_id):
    return db.query(Run).filter(Run.id == run_id).first()

