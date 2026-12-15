import pytest
from fastapi.testclient import TestClient
from app import auth
from app.main import app

@pytest.fixture
def clients(monkeypatch,tmp_path):
    monkeypatch.delenv("VERCEL",raising=False)
    monkeypatch.setenv("DETECTOR_ADMIN","reviewer")
    monkeypatch.setattr(auth,"database",tmp_path/"history.sqlite")
    users = []
    for username in ("student","reviewer"):
        client = TestClient(app,headers={"X-Detector":"account"})
        assert client.post("/api/auth/signup",json={"username":username,"password":"local-test-password"}).status_code==201
        users.append(client)
    return users

def test_history_and_admin(clients):
    student,reviewer = clients
    data = student.post("/api/assess",json={"q":"St Philomena College Puttur","live":False,"save":True}).json()
    url = "/api/history/"+data["report_id"]
    assert student.get("/api/history").json()[0]["name"] == data["name"]
    assert reviewer.get("/api/history").json()==[]
    assert reviewer.get(url+"/pdf").status_code==404
    assert reviewer.delete(url).status_code==404
    assert student.get(url+"/pdf").content.startswith(b"%PDF")
    assert student.get("/api/admin").status_code==403
    cases = reviewer.get("/api/admin").json()["pending"]
    review = "/api/admin/review/"+cases[0]["id"]
    assert student.post(review,json={"note":"checked"}).status_code==403
    assert reviewer.post(review,json={"note":"checked"}).status_code==200
    assert len(reviewer.get("/api/admin").json()["pending"])==len(cases)-1
    assert student.delete(url).status_code==200
    assert not student.get("/api/history").json()
