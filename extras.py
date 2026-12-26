"""Essay tags, knowledge graph, MCQ bank with spaced repetition."""
import json, re
from datetime import date, timedelta
import networkx as nx
import core

THEMES = {"Society and justice": {"women", "education", "poverty", "equality", "society"},
          "Technology and future": {"ai", "technology", "digital", "space", "cyber"},
          "Environment and development": {"climate", "forest", "water", "development", "economy"},
          "Democracy and ethics": {"democracy", "constitution", "ethics", "governor", "court"}}

def essay_themes(text):
    words = set(re.findall(r"[a-z]+", text.lower()))
    return [t for t, k in THEMES.items() if words & k]

def graph(aid):
    """Neighbourhood of one article: syllabus topic, themes, PYQs, related articles."""
    rows = core.articles(days=3650)
    g = nx.Graph()
    for a in rows:
        g.add_edge(f"article:{a['id']}", f"topic:{a['topic']}")
        for t in essay_themes(a["title"] + " " + a["summary"]):
            g.add_edge(f"article:{a['id']}", f"essay:{t}")
    a = core.article(aid)
    node, text = f"article:{aid}", a["title"] + " " + a["summary"]
    g.add_node(node)
    for q in core.match_pyqs(text):
        g.add_edge(node, f"pyq:{q['year']} {q['question']}")
    others = [r for r in rows if r["id"] != aid]
    for i, _ in core.rank(text, [r["title"] + " " + r["summary"] for r in others]):
        g.add_edge(node, f"article:{others[i]['id']}")
    return {"article": a["title"], "links": sorted(g.neighbors(node))}

def init():
    with core.db() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS mcq(id INTEGER PRIMARY KEY, article INTEGER,
            question TEXT, options TEXT, answer INTEGER, evidence TEXT, box INTEGER DEFAULT 0, due TEXT)""")

def parse_mcqs(raw, source):
    """Keep only well-formed MCQs whose evidence sentence really is in the source."""
    try:
        items = json.loads(re.search(r"\[.*\]", raw or "", re.S).group())
    except (AttributeError, ValueError):
        return []
    norm = lambda s: " ".join(str(s).lower().split())
    return [m for m in items if isinstance(m, dict) and isinstance(m.get("options"), list)
            and len(m["options"]) == 4 and m.get("answer") in (0, 1, 2, 3) and m.get("question")
            and len(norm(m.get("evidence", ""))) > 15 and norm(m["evidence"]) in norm(source)]

def make_mcqs(aid):
    with core.db() as c:
        if c.execute("SELECT 1 FROM mcq WHERE article=?", (aid,)).fetchone():
            return 0  # cached: no second LLM call
    a = core.article(aid)
    source = a["title"] + ". " + a["summary"]
    raw = core.llm('Using only this text, return a JSON list of 2 MCQs with keys "question", "options" '
                   '(4 strings), "answer" (0-3), "evidence" (exact sentence from the text).\n' + source)
    good = parse_mcqs(raw, source)
    with core.db() as c:
        for m in good:
            c.execute("INSERT INTO mcq(article,question,options,answer,evidence,due) VALUES(?,?,?,?,?,?)",
                      (aid, m["question"], json.dumps(m["options"]), m["answer"], m["evidence"],
                       date.today().isoformat()))
    return len(good)

def due():
    with core.db() as c:
        rows = c.execute("SELECT id,question,options FROM mcq WHERE due<=?", (date.today().isoformat(),))
        return [dict(r) | {"options": json.loads(r["options"])} for r in rows]

def grade(mid, choice):
    with core.db() as c:
        r = c.execute("SELECT * FROM mcq WHERE id=?", (mid,)).fetchone()
        if not r:
            return None
        ok = choice == r["answer"]
        box = min(r["box"] + 1, 4) if ok else 0
        nxt = date.today() + timedelta(days=[1, 3, 7, 14, 30][box])
        c.execute("UPDATE mcq SET box=?, due=? WHERE id=?", (box, nxt.isoformat(), mid))
    return {"correct": ok, "evidence": r["evidence"], "next_review": nxt.isoformat()}
