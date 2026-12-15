import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.checks.programmes import QR

client = TestClient(app)
pytestmark = pytest.mark.usefixtures("signed_in")

def report(q, **fields):
    response = client.post("/api/assess",json={"q":q,"live":False,**fields})
    assert response.status_code==200
    data = response.json()
    assert len(data["checks"])==sum(data["totals"].values())==11
    assert all(c["url"] and c["checked_at"] for c in data["checks"])
    return data

def test_affiliation():
    data = report("Jain College of Engineering",programme="CSE",year=2026,qr=QR)
    assert data["verdict"]=="Genuine"
    assert all(data["checks"][i]["status"]=="pass" for i in (1,2,6,9))
    assert report("C-1306",programme="CSE",year=2025,qr=QR)["checks"][9]["status"]=="unknown"
    assert report("C-1306",programme="Law")["verdict"]=="Unverified"

def test_accreditation():
    assert report("mite.ac.in",programme="Mechatronics",year=2027)["checks"][4]["status"]=="pass"
    assert report("C-1402",programme="ECE",year=2027)["checks"][4]["status"]=="unknown"

def test_codes():
    assert report("S-19329")["checks"][2]["status"]=="pass"
    assert report("U-0233")["verdict"]=="Genuine"
    assert report("du.ac.in")["checks"][5]["status"]=="pass"

def test_guard():
    assert report("University of Delhi",offer="Guaranteed degree! Pay now!")["verdict"]=="Unverified"
    assert report("University of Delhi",website="example.in",email="x@other.in")["verdict"]=="Unverified"
    assert report("University of Delhi",website="example.in",offer="cash only")["verdict"]=="Likely Fake"
    assert report("Global Human Peace University")["verdict"]=="Likely Fake"

def test_lookalikes_and_autonomy():
    for site in ("du.ac.in.example.in","mangaloreuniverslty.ac.in"):
        result = report(site)
        assert result["verdict"]=="Unverified"
        assert "lookalike" in result["checks"][7]["evidence"]
    assert "lookalike" in report("University of Delhi",website="duu.ac.in")["checks"][7]["evidence"]
    assert report("St Philomena's College Mysuru")["checks"][0]["status"]=="pass"
    assert report("Andhra Loyola College, Vijayawada – 520 008")["checks"][0]["status"]=="unknown"

def test_bad_qr():
    assert client.post("/api/qr",files={"file":("fake.png",b"invalid")}).status_code==422
    assert report("C-1306",programme="CSE",qr=QR+".example")["checks"][9]["status"]=="unknown"

def test_puttur_aliases():
    for query in ("St. Philomena College Puttur","St Philomena College",
                  "St.Philomena’s College (Autonomous), Puttur", "Saint Philomenas College Puttur",
                  "C-16811","spcputtur.ac.in"):
        data = report(query)
        assert data["verdict"]=="Genuine"
        assert "C-16811" in data["checks"][2]["evidence"]
        assert "Autonomous_Colleges_list" in data["checks"][0]["url"]
    assert len(report("St Philomena's College")["suggestions"])==2
    assert "C-17453" in report("St Philomena’s College, Mysuru")["checks"][2]["evidence"]

def test_iipm_notice_is_scoped_to_delhi():
    data = report("IIPM")
    assert data["verdict"]=="Unverified"
    assert "2019" in data["reason"]
    delhi,*others = data["suggestions"]
    for name in (delhi,"IIPM Delhi","Indian Institute of Planning & Management"):
        check = report(name)["checks"][0]
        assert check["status"]=="fail" and "IIPM" in check["url"]
    for name in others:
        result = report(name)
        assert result["checks"][2]["status"]=="pass"
        assert "Qutub" not in result["reason"]


def test_naac_grade_check_covers_current_expired_ambiguous_and_missing():
    current = report("University of Delhi")["checks"][3]
    assert current["title"] == "NAAC grade"
    assert current["status"] == "pass"
    assert "U-0120" in current["evidence"]
    assert "A++" in current["evidence"]
    assert "Cycle 2" in current["evidence"]
    assert "2025-08-08 to 2030-08-07" in current["evidence"]
    assert current["source"] == "NAAC portal"
    assert "naac.gov.in" in current["url"]

    expired = report("Mangalore University")["checks"][3]
    assert expired["title"] == "NAAC grade"
    assert expired["status"] == "unknown"
    assert "U-0233" in expired["evidence"]
    assert "Cycle 3" in expired["evidence"]
    assert "2021-02-15 to 2026-02-14" in expired["evidence"]
    assert "Expired" in expired["evidence"]

    ambiguous = report("St Philomena's College")["checks"][3]
    assert ambiguous["title"] == "NAAC grade"
    assert ambiguous["status"] == "unknown"
    assert "Ambiguous" in ambiguous["evidence"]

    missing = report("Zzxqwerty Academy")["checks"][3]
    assert missing["title"] == "NAAC grade"
    assert missing["status"] == "unknown"
