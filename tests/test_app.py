import os, tempfile
os.environ["DB_PATH"] = os.path.join(tempfile.mkdtemp(), "t.db")
import core
from app import app

def test_flow():
    assert core.add("Governor and federalism", "Court ruling on a bill", "http://x/1", "")
    assert not core.add("Governor and federalism", "copy", "http://x/2", "")
    assert not core.add("Film star wedding", "Photos", "http://x/3", "")
    c = app.test_client()
    assert b"Governor" in c.get("/").data
    assert c.get("/articles/1").get_json()["pyqs"]
    assert c.post("/chat", json={"question": "governor federalism"}).get_json()["sources"]
    assert c.post("/chat", json={}).status_code == 400
