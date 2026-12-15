import json
import time
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from app.main import app
from cli import main

client = TestClient(app)


@pytest.mark.parametrize("name,code", [
    ("Mangalore University", 0), ("St. Philomena College Puttur", 0),
    ("Global Human Peace University", 1), ("Indian Institute of Planning and Management", 1),
    ("IIPM", 2), ("Zzxqwerty Academy", 2), ("x"*200, 2),
    ("", 3), ("   ", 3), ("' OR 1=1 --", 3), ("🎓🎓", 3)
])
def test_cli(name, code, capsys):
    assert main([name, "--json"]) == code
    data = json.loads(capsys.readouterr().out)
    if code == 3:
        assert data["error"]
    else:
        assert sum(data["totals"].values()) == len(data["checks"]) == 11


@pytest.mark.usefixtures("signed_in")
@pytest.mark.parametrize("bad", [{"website":"bad url"}, {"founded":1200}, {"founded":3000}, {"q":"🎓🎓"}, {"q":""}])
def test_invalid(bad):
    assert client.post("/api/assess", json={"q":"Mangalore University", **bad}).status_code == 422


@pytest.mark.usefixtures("signed_in")
def test_claims():
    start = time.monotonic()
    response = client.post("/api/assess", json={"q":"Unlisted Academy","website":"example.com"})
    assert response.status_code == 200 and response.json()["verdict"] == "Unverified"
    assert time.monotonic() - start < 10
    report = client.post("/api/assess", json={"q":"Mangalore University", "live":False,
                                             "email":"example@gmail.com"}).json()
    assert report["verdict"] == "Unverified"
    assert "Free email provider mismatch" in report["checks"][7]["evidence"]


def test_public_data():
    rows = json.loads(Path("data/ugc-fake-universities.json").read_text(encoding="utf8"))
    assert len(rows) == 32
    assert all(all(row.get(key) for key in ("name","state","source_url","fetch_date")) for row in rows)


def test_stalled_lookups(monkeypatch):
    from app.checks import domain
    from app.assessment import assess, Assessment
    from app.main import verify
    monkeypatch.setattr(domain, "LOOKUP_SECONDS", 0.05)
    monkeypatch.setattr(domain, "tls", lambda host: time.sleep(1))
    monkeypatch.setattr(domain, "registration", lambda host: time.sleep(1))
    data = Assessment(q="Mangalore University")
    info = verify(data.q)
    start = time.monotonic()
    report = assess(data, info)
    assert time.monotonic() - start < 0.8
    assert report["verdict"] == "Genuine"
    website = report["checks"][7]
    assert website["status"] == "unknown" and "timed out" in website["evidence"]
