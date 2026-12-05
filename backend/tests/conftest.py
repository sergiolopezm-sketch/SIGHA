"""Pytest configuration and database fixtures for SIGHA.
"""
import pytest
from app.db.database import SessionLocal


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
