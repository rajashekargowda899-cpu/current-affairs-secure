"""Essay tags, knowledge graph, MCQ bank with spaced repetition."""
import json, re
from datetime import date, timedelta
import networkx as nx
import core
from pathlib import Path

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
    for item in items:
        if not isinstance(item, dict):
            continue
        evidence = item.get("evidence")
        if not isinstance(evidence, str):
            continue
        evidence = evidence.strip()
        if evidence.endswith(".") and evidence not in source:
            without_period = evidence[:-1]
            if source.rstrip().endswith(without_period):
                item["evidence"] = without_period
    return [m for m in items if isinstance(m, dict) and isinstance(m.get("options"), list)
            and len(m["options"]) == 4 and m.get("answer") in (0, 1, 2, 3) and m.get("question")
            and len(norm(m.get("evidence", ""))) > 15 and norm(m["evidence"]) in norm(source)]

def make_mcqs(aid):
    article = core.article(aid)
    if not article:
        return 0

    # Optional full article text. Otherwise use the stored RSS summary.
    full_text_path = Path("data/article_text") / f"{aid}.txt"
    body = (
        full_text_path.read_text(encoding="utf-8-sig").strip()
        if full_text_path.is_file()
        else ""
    )
    body = body or (article["summary"] or "").strip()
    if not body:
        return 0

    # Give the local model manageable sections. Keep sentences together.
    sentences = re.split(r"(?<=[.!?])\s+|\n+", body)
    sections = []
    current = []
    length = 0
    for sentence in sentences:
        sentence = sentence.strip()
        if not sentence:
            continue
        if current and length + len(sentence) > 1800:
            sections.append(" ".join(current))
            current, length = [], 0
        current.append(sentence)
        length += len(sentence) + 1
    if current:
        sections.append(" ".join(current))

    def normalize(text):
        return " ".join(re.findall(r"\w+", text.casefold()))

    with core.db() as conn:
        saved = conn.execute(
            "SELECT question FROM mcq WHERE article = ?", (aid,)
        ).fetchall()
    seen = {normalize(row["question"]) for row in saved}
    previous = [row["question"] for row in saved]
    added = 0

    for number, section in enumerate(sections, 1):
        prompt = (
            "You are building a UPSC revision quiz from one article excerpt.\n"
            "First identify the distinct exam-relevant facts the excerpt explains. "
            "Consider institutions and their powers, rules and procedures, "
            "policy objectives, causes, consequences, and important distinctions. "
            "Use a category only when the excerpt provides enough information.\n"
            "Compare those facts with the questions already saved below. "
            "For EACH important fact that is still uncovered, write one MCQ. "
            "Continue until you have covered all supported, uncovered points. "
            "Do not set a fixed question count. Skip duplicate facts and trivia.\n"
            "Each question must stand on its own and have exactly one correct answer. "
            "Use four plausible options of the same kind. "
            "Copy a supporting passage of at least 16 characters EXACTLY from "
            "the excerpt for each answer. Do not paraphrase the evidence.\n"
            'Return only a JSON array. Each item must have "question", '
            '"options" (four strings), "answer" (integer 0–3), and "evidence". '
            "Return [] if no supported exam points remain.\n\n"
            f"Article: {article['title']}\n"
            f"GS topic: {article['topic']}\n"
            f"Already saved questions: {json.dumps(previous, ensure_ascii=False)}\n"
            f"Excerpt:\n{section}"
        )
        raw = core.llm(prompt)
        if not raw:
            print(f"Article {aid}, section {number}: no model reply.", flush=True)
            continue

        items = parse_mcqs(raw, section)
        print(
            f"Article {aid}, section {number}: {len(section.split())} words, "
            f"{len(items)} validated MCQ(s) before duplicate filtering.",
            flush=True,
        )
        if not items:
            print(f"Article {aid}, section {number}: no valid MCQs.", flush=True)
            continue

        with core.db() as conn:
            # Recheck saved rows inside the transaction in case two tabs opened.
            conn.execute("BEGIN IMMEDIATE")
            seen.update(
                normalize(row["question"])
                for row in conn.execute(
                    "SELECT question FROM mcq WHERE article = ?", (aid,)
                )
            )
            for item in items:
                if not isinstance(item, dict):
                    continue
                question = item.get("question")
                options = item.get("options")
                answer = item.get("answer")
                if (
                    not isinstance(question, str) or not question.strip()
                    or not isinstance(options, list) or len(options) != 4
                    or not all(isinstance(x, str) and x.strip() for x in options)
                    or len({normalize(x) for x in options}) != 4
                    or type(answer) is not int or not 0 <= answer < 4
                ):
                    continue

                key = normalize(question)
                if not key or key in seen:
                    continue

                conn.execute(
                    """INSERT INTO mcq
                       (article, question, options, answer, evidence, due)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (aid, question.strip(), json.dumps(options), answer,
                    item["evidence"], date.today().isoformat()),
                )
                seen.add(key)
                previous.append(question.strip())
                added += 1

    return added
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
