from app.verdict import decide

def test_conflict():
    assert decide({"status":"pass"},{"status":"fail"},{"status":"unknown"})[0]=="Unverified"

def test_aishe_alone():
    assert decide({"status":"unknown"},{"status":"unknown"},{"status":"pass"})[0]=="Unverified"
