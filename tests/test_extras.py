import json, core, extras
from test_app import app

def test_graph_and_revision(monkeypatch):
    core.add("Court and Governor case", "The court ruled on the bill today.", "http://x/9", "")
    aid = core.articles()[0]["id"]
    c = app.test_client()
    assert c.get(f"/articles/{aid}/graph").get_json()["links"]
    m = {"question": "Q", "options": list("abcd"), "answer": 1, "evidence": core.article(aid)["summary"]}
    monkeypatch.setattr(core, "llm", lambda p: json.dumps([m, m | {"evidence": "invented sentence not there"}]))
    assert c.post(f"/articles/{aid}/mcqs").get_json()["added"] == 1
    mid = c.get("/api/due").get_json()[0]["id"]
    assert c.post(f"/api/grade/{mid}", json={"choice": 1}).get_json()["correct"]
    assert c.get("/api/due").get_json() == []
    assert c.get("/revise").status_code == 200
