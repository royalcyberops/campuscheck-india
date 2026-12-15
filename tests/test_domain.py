from unittest.mock import patch
from app.checks import domain

def test_missing():
    assert domain.check("",None)[0]["status"] == "unknown"

def test_timeout():
    with patch.object(domain,"tls",side_effect=TimeoutError), patch.object(domain,"registration",side_effect=TimeoutError):
        assert all(c["status"]=="unknown" for c in domain.check("example.in",None))

def test_academic_suffix():
    with patch.object(domain,"tls",return_value="Valid"), patch.object(domain,"registration",return_value=("2004-02-28","Registrar","RDAP","https://rdap.org")) as rdap:
        result = domain.check("www.du.ac.in","1922")
        rdap.assert_called_once_with("du.ac.in")
        assert "1922" in result[1]["evidence"]
