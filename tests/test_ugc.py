import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)
pytestmark = pytest.mark.usefixtures("signed_in")

def verify(query):
    return client.get("/api/verify",params={"q":query}).json()

def test_warning():
    data = verify("Global Human Peace University")
    assert data["verdict"] == "Likely Fake"
    assert data["checks"][1]["status"] == "fail"

def test_typo():
    data = verify("Global Human Peace Universiti")
    assert data["verdict"] == "Unverified"
    assert "Global Human Peace University" in data["suggestions"]

def test_site():
    assert verify("https://www.du.ac.in/admissions")["verdict"] == "Genuine"
    assert verify("du.ac.in.example.in")["verdict"] == "Unverified"

def test_unknown():
    assert verify("Unlisted Test Academy")["verdict"] == "Unverified"

def test_invalid():
    assert client.get("/api/verify",params={"q":"http://127.0.0.1"}).status_code == 422
