import security
from test_app import app

def test_login_and_limit(monkeypatch):
    security.hits.clear()
    monkeypatch.setenv("APP_PASSWORD", "long-test-password")
    c = app.test_client()
    assert c.get("/").status_code == 401
    auth = ("user", "long-test-password")
    assert c.get("/", auth=auth).status_code == 200
    codes = [c.post("/chat", json={}, auth=auth).status_code for _ in range(11)]
    assert codes[0] == 400 and codes[-1] == 429
    security.hits.clear()
