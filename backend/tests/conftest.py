import os
import sys
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

BACKEND_DIR = Path(__file__).resolve().parents[1]
ROOT_DIR = Path(__file__).resolve().parents[2]
for p in (str(BACKEND_DIR), str(ROOT_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from app.core.database import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402
from database.seeds.seed_demo_data import seed_all  # noqa: E402

TEST_DB_URL = "sqlite:///./test_landscope.db"
engine = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    if os.path.exists("test_landscope.db"):
        os.remove("test_landscope.db")
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        seed_all(db)
    finally:
        db.close()
    yield
    engine.dispose()
    if os.path.exists("test_landscope.db"):
        os.remove("test_landscope.db")


@pytest.fixture()
def db_session():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture()
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def _login_headers(client: TestClient, email: str) -> dict:
    res = client.post("/api/auth/login", json={"email": email, "password": "Admin@123"})
    assert res.status_code == 200, res.text
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def admin_headers(client):
    return _login_headers(client, "admin@landscope.gov.in")


@pytest.fixture()
def planner_headers(client):
    return _login_headers(client, "planner@landscope.gov.in")


@pytest.fixture()
def records_headers(client):
    return _login_headers(client, "records@landscope.gov.in")


@pytest.fixture()
def gis_headers(client):
    return _login_headers(client, "gis@landscope.gov.in")


@pytest.fixture()
def reviewer_headers(client):
    return _login_headers(client, "reviewer@landscope.gov.in")