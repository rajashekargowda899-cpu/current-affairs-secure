import csv, html, json, os, re, sqlite3
from datetime import date, timedelta
import feedparser, requests
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

DB = os.getenv("DB_PATH", "data/news.db")
SYLLABUS = json.load(open("data/syllabus.json", encoding="utf-8"))

def db():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    return c

def init():
    with db() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS articles(id INTEGER PRIMARY KEY, title TEXT,
            summary TEXT, link TEXT UNIQUE, published TEXT, gs TEXT, topic TEXT)""")

def classify(text):
    """Keyword baseline. Returns (paper, topic), or None if not relevant."""
    words = set(re.findall(r"[a-z]+", text.lower()))
    score, gs, topic = max((len(words & set(t["keywords"])), t["gs"], t["topic"]) for t in SYLLABUS)
    return (gs, topic) if score else None

def add(title, summary, link, published):
    summary = html.unescape(re.sub(r"<[^>]+>", " ", summary))
    label = classify(title + " " + summary)
    if not label:
        return 0
    with db() as c:
        if c.execute("SELECT 1 FROM articles WHERE lower(title)=lower(?)", (title,)).fetchone():
            return 0
        return c.execute("INSERT OR IGNORE INTO articles(title,summary,link,published,gs,topic)"
                         " VALUES(?,?,?,?,?,?)", (title, summary, link, published, *label)).rowcount

def collect(url):
    r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
    r.raise_for_status()
    feed = feedparser.parse(r.content)
    if not feed.entries:
        print("No entries from", url, getattr(feed, "bozo_exception", ""))
    n = 0
    for e in feed.entries:
        t = e.get("published_parsed")
        day = date(*t[:3]).isoformat() if t else ""   # blank = feed gave no date
        n += add(e.get("title", ""), e.get("summary", ""), e.get("link", ""), day)
    return n

def articles(gs="", days=30):
    since = (date.today() - timedelta(days=days)).isoformat()
    with db() as c:
        return [dict(r) for r in c.execute(
            "SELECT * FROM articles WHERE (published='' OR published>=?) AND (?='' OR gs=?)"
            " ORDER BY published DESC", (since, gs, gs))]

def article(aid):
    with db() as c:
        r = c.execute("SELECT * FROM articles WHERE id=?", (aid,)).fetchone()
    return dict(r) if r else None

_model = None

def rank(query, docs, k=3, floor=0.1):
    if not docs:
        return []
    name = os.getenv("EMBED_MODEL")  # e.g. intfloat/multilingual-e5-small
    if name:
        global _model
        from sentence_transformers import SentenceTransformer
        _model = _model or SentenceTransformer(name)
        v = _model.encode(["passage: " + d for d in docs] + ["query: " + query], normalize_embeddings=True)
        scores = v[:-1] @ v[-1]
        floor = float(os.getenv("EMBED_FLOOR", "0.8"))  # tune on your own data
        return [(i, round(float(scores[i]), 2)) for i in scores.argsort()[::-1][:k] if scores[i] >= floor]
    try:
        m = TfidfVectorizer(stop_words="english").fit_transform(docs + [query])
    except ValueError:
        return []
    scores = cosine_similarity(m[-1], m[:-1])[0]
    return [(i, round(float(scores[i]), 2)) for i in scores.argsort()[::-1][:k] if scores[i] >= floor]

def match_pyqs(text):
    with open("data/pyq.csv", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    return [rows[i] | {"score": s} for i, s in rank(text, [r["question"] for r in rows])]

def llm(prompt):
    """Any OpenAI-compatible chat API. Returns None if not configured or failing."""
    url, key, model = (os.getenv(n) for n in ("LLM_URL", "LLM_KEY", "LLM_MODEL"))
    if not (url and key and model):
        return None
    try:
        r = requests.post(url, headers={"Authorization": f"Bearer {key}"}, timeout=(5, 180),
                          json={"model": model, "messages": [{"role": "user", "content": prompt}]})
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]
    except (requests.RequestException, KeyError, IndexError, TypeError, ValueError) as exc:
        print(f"LLM request failed: {type(exc).__name__}: {exc}", flush=True)
        return None
def answer(q):
    rows = articles(days=3650)
    hits = [rows[i] for i, _ in rank(q, [r["title"] + " " + r["summary"] for r in rows], floor=0.05)]
    # Hindi needs the LLM to rewrite the query, because the articles and search are English.
    if not hits and not os.getenv("EMBED_MODEL") and re.search(r"[\u0900-\u097F]", q):
        en = llm("Translate to English. Reply with the translation only: " + q)
        if en and not re.search(r"[\u0900-\u097F]", en):
            return answer(en) | {"answer_language_note": "हिंदी प्रश्न का अनुवाद करके खोजा गया"}
    if not hits:
        return {"answer": "No matching article found. / कोई संबंधित लेख नहीं मिला।", "sources": []}
    context = "\n".join(f"- {h['title']}: {h['summary']}" for h in hits)
    text = llm(f"Answer only from these articles, in the question's language.\n{context}\nQuestion: {q}")
    return {"answer": text or "LLM not configured. Related articles are listed below.",
            "sources": [{"title": h["title"], "link": h["link"], "published": h["published"]} for h in hits]}

def make_questions(a):
    text = llm("Using only this text, write 2 UPSC Prelims MCQs with answers and the supporting "
               f"sentence, and 1 Mains question.\n{a['title']}\n{a['summary']}")
    return {"questions": text or "Set LLM_URL, LLM_KEY and LLM_MODEL to generate questions.",
            "source": a["link"]}
