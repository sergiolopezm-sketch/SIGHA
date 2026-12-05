"""Database configuration, engine and session management for SIGHA.
SQLite database engine with foreign key support enabled.
Uses an absolute file path so that it is consistent across any working directory.
"""
import os
from sqlalchemy import create_engine, event
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.engine import Engine

# Set absolute path in backend root
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DB_PATH = os.path.join(BASE_DIR, "sigha.db").replace("\\", "/")

# En Vercel el disco del proyecto es de solo lectura: se copia la BD a /tmp para poder escribir.
if os.environ.get("VERCEL"):
    import shutil
    _tmp = "/tmp/sigha.db"
    if not os.path.exists(_tmp):
        shutil.copyfile(DB_PATH, _tmp)
    DB_PATH = _tmp

SQLALCHEMY_DATABASE_URL = f"sqlite:///{DB_PATH}"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False}
)

# Enable foreign keys for SQLite
@event.listens_for(Engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
