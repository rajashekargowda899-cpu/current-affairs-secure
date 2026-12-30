import core
import pytest
from datetime import date, timedelta
from unittest.mock import Mock


def test_flow(client, monkeypatch):
    assert core.add("Governor and federalism", "Court ruling on a bill", "http://x/1", "")
    assert not core.add("Governor and federalism", "copy", "http://x/2", "")
    assert not core.add("Film star wedding", "Photos", "http://x/3", "")
    assert b"Governor" in client.get("/").data
    question = "Discuss the role of the Governor in Indian federalism."
    monkeypatch.setattr(core, "match_pyqs", lambda text: [{"year": "TEST", "gs": "GS-II", "question": question, "score": 0.9}])
    response = client.get("/articles/1")
    assert response.status_code == 200
    assert response.mimetype == "text/html"
    assert b"Related past questions" in response.data
    assert question.encode() in response.data
    assert client.post("/chat", json={"question": "governor federalism"}).get_json()["sources"]
    assert client.post("/chat", json={}).status_code == 400


def test_prelims_navigation(client):
    home = client.get("/")
    assert b'href="/prelims"' in home.data
    page = client.get("/prelims")
    assert page.status_code == 200
    assert b"Prelims practice" in page.data


@pytest.mark.parametrize("payload", [None, [], ["question"], 123, "hello", True, {},
                                    {"question": None}, {"question": 123},
                                    {"question": []}, {"question": {}},
                                    {"question": "  "}])
def test_invalid_chat_input(client, payload):
    response = client.post("/chat", json=payload)
    assert response.status_code == 400
    assert response.get_json()["error"] == "Send a question"


def test_invalid_json_body(client):
    response = client.post("/chat", data="{invalid", content_type="application/json")
    assert response.status_code == 400


@pytest.mark.parametrize("days", ["", "not-a-number", "1.5", "0", "-1", "3651", "100000000000"])
def test_invalid_days(client, days):
    assert client.get("/", query_string={"days": days}).status_code == 400


def test_valid_day_and_gs_filters(client):
    today = date.today()
    assert core.add("Governor and federalism", "Court ruling", "https://example.org/1", today.isoformat())
    assert core.add("RBI inflation", "Economy and monetary policy", "https://example.org/2", (today - timedelta(days=10)).isoformat())
    assert b"Governor and federalism" in client.get("/?days=1").data
    assert b"RBI inflation" not in client.get("/?days=7").data
    assert b"RBI inflation" in client.get("/?days=30").data
    assert b"RBI inflation" not in client.get("/?days=30&gs=GS-II").data
    assert client.get("/?days=3650").status_code == 200


def test_article_without_related_questions(client, monkeypatch):
    assert core.add("Governor and federalism", "Court ruling", "https://example.org/1", "")
    monkeypatch.setattr(core, "match_pyqs", lambda text: [])
    assert b"No similar past question found." in client.get("/articles/1").data
    assert client.get("/articles/999").status_code == 404


def test_pyq_matching(client, tmp_path, monkeypatch):
    # Test actual TF-IDF matching against a small synthetic fixture, not the
    # evolving production PYQ dataset.
    data = tmp_path / "data"
    data.mkdir()
    (data / "pyq.csv").write_text(
        "year,gs,question\nTEST,GS-II,Discuss governor and federalism.\n"
        "TEST,GS-III,Explain monetary policy and inflation.\n", encoding="utf-8"
    )
    monkeypatch.chdir(tmp_path)
    assert core.add("Governor and federalism", "Court ruling", "https://example.org/1", "")
    response = client.get("/articles/1")
    assert b"Discuss governor and federalism." in response.data
    assert b"Explain monetary policy and inflation." not in response.data


def test_rss_ingestion_and_deduplication(client, monkeypatch):
    rss = b'''<?xml version="1.0"?><rss version="2.0"><channel><title>Fixture</title>
        <item><title>Governor and federalism</title><description>Court ruling</description>
        <link>https://example.org/1</link></item>
        <item><title>Film star wedding</title><description>Celebrity photos</description>
        <link>https://example.org/2</link></item></channel></rss>'''
    monkeypatch.setattr(core.requests, "get", lambda *a, **k: Mock(content=rss))
    assert core.collect("https://example.org/feed") == 1
    assert core.collect("https://example.org/feed") == 0
    assert len(core.articles()) == 1
