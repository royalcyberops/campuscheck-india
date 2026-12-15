import pytest
from app import auth

@pytest.fixture(scope="module")
def signed_in(request, tmp_path_factory):
    client = request.module.client
    with pytest.MonkeyPatch.context() as patch:
        patch.delenv("VERCEL", raising=False)
        patch.setattr(auth, "database", tmp_path_factory.mktemp("account") / "test.sqlite")
        response = client.post("/api/auth/signup", headers={"X-Detector":"account"},
                               json={"username":"TestStudent","password":"temporary-test-password"})
        assert response.status_code == 201
        yield
        client.cookies.clear()
