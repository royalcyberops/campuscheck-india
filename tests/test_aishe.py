from app.main import verify

def test_location_suffix():
    result = verify("Mangalore University")
    assert "U-0233" in result["checks"][2]["evidence"]
    assert result["year"] == "1980"

def test_metadata():
    for check in verify("University of Delhi")["checks"]:
        assert all(check[k] for k in ("source","url","checked_at","status","evidence"))
