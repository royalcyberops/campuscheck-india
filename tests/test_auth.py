from fastapi.testclient import TestClient
from app import auth
from app.main import app

def test_account_flow(monkeypatch,tmp_path):
    monkeypatch.delenv("VERCEL",raising=False)
    monkeypatch.setattr(auth,"database",tmp_path/"accounts.sqlite")
    client = TestClient(app,headers={"X-Detector":"account"})
    data = {"username":"Student023","password":"local-only-test-password"}
    response = client.post("/api/auth/signup",json=data)
    assert response.status_code==201
    assert "httponly" in response.headers["set-cookie"].lower()
    token = client.cookies.get(auth.cookie)
    assert 'id="search"' in client.get("/?q=IIPM").text
    assert client.get("/api/coverage").status_code==200
    assert client.get("/api/auth/session").json()["username"]=="Student023"
    assert client.post("/api/auth/logout").status_code==200
    client.cookies.set(auth.cookie,token)
    assert client.get("/api/coverage").status_code==401
    assert client.get("/api/auth/session").json()["username"] is None
    client.cookies.clear()
    data["username"]="student023"
    assert client.post("/api/auth/signup",json=data).status_code==409
    assert client.post("/api/auth/login",json=dict(data,password="wrong-test-password")).status_code==401
    assert client.post("/api/auth/login",json=data).json()["username"]=="Student023"
    assert data["password"].encode() not in auth.database.read_bytes()

def test_signed_out_access():
    client = TestClient(app)
    for url in ("/", "/?q=IIPM", "/index.html"):
        page = client.get(url)
        assert 'id="credentials"' in page.text and 'id="search"' not in page.text
        assert "no-store" in page.headers["cache-control"]
    for url in ("/api/verify?q=IIPM","/api/coverage","/api/domain?q=du.ac.in","/docs"):
        assert client.get(url).status_code==401
    for url in ("/api/assess","/api/qr"):
        assert client.post(url).status_code==401

def test_form_validation():
    client = TestClient(app)
    data = {"username":"student","password":"tooshort"}
    assert client.post("/api/auth/signup",json=data).status_code==403
    invalid = client.post("/api/auth/signup",headers={"X-Detector":"account"},json=data)
    assert invalid.status_code==422 and "tooshort" not in invalid.text
