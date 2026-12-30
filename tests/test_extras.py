import json, core, extras
import pytest

def test_graph_and_revision(client, monkeypatch):
    core.add("Court and Governor case", "The court ruled on the bill today.", "http://x/9", "")
    aid = core.articles()[0]["id"]
    c = client
    assert c.get(f"/articles/{aid}/graph").get_json()["links"]
    m = {"question": "Q", "options": list("abcd"), "answer": 1, "evidence": core.article(aid)["summary"]}
    monkeypatch.setattr(core, "llm", lambda p: json.dumps([m, m | {"evidence": "invented sentence not there"}]))
    assert c.post(f"/articles/{aid}/mcqs").get_json()["added"] == 1
    mid = c.get("/api/due").get_json()[0]["id"]
    assert c.post(f"/api/grade/{mid}", json={"choice": 1}).get_json()["correct"]
    assert c.get("/api/due").get_json() == []
    assert c.get("/revise").status_code == 200


@pytest.mark.parametrize("payload", [None, [], "invalid", {}, {"choice": None},
                                    {"choice": -1}, {"choice": 4},
                                    {"choice": "1"}, {"choice": True}, {"choice": 1.0}])
def test_invalid_grade_does_not_change_progress(client, monkeypatch, payload):
    assert core.add("Court and Governor case", "The court ruled on the bill today.", "http://x/9", "")
    aid = core.articles()[0]["id"]
    m = {"question": "Q", "options": list("abcd"), "answer": 1, "evidence": core.article(aid)["summary"]}
    monkeypatch.setattr(core, "llm", lambda p: json.dumps([m]))
    assert client.post(f"/articles/{aid}/mcqs").get_json()["added"] == 1
    before = client.get("/api/due").get_json()
    mid = before[0]["id"]
    response = client.post(f"/api/grade/{mid}", json=payload)
    assert response.status_code == 400
    assert client.get("/api/due").get_json() == before
