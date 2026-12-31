from flask import Flask, jsonify, render_template, render_template_string, request, abort
import core, extras, security
import truststore
import json
truststore.inject_into_ssl()

app = Flask(__name__)
app.before_request(security.check)
from prelims import bp
app.register_blueprint(bp)
core.init()
extras.init()

@app.get("/revise")
def revise():
    return render_template("revise.html")

@app.get("/api/due")
def due():
    return jsonify(extras.due())

@app.post("/api/grade/<int:mid>")
def grade(mid):
    payload = request.get_json(silent=True)
    choice = payload.get("choice") if isinstance(payload, dict) else None

    if type(choice) is not int or not 0 <= choice <= 3:
        return jsonify(error="Choice must be an integer from 0 to 3"), 400

    result = extras.grade(mid, choice)
    if result is None:
        abort(404)
    return jsonify(result)

@app.get("/articles/<int:aid>/graph")
def graph(aid):
    core.article(aid) or abort(404)
    return jsonify(extras.graph(aid))


@app.get("/articles/<int:aid>/connections")
def connections(aid):
    article = core.article(aid) or abort(404)
    graph_data = extras.graph(aid)

    related_articles = []
    topics = []
    themes = []
    questions = []

    for link in graph_data["links"]:
        kind, _, value = link.partition(":")

        if kind == "article" and value.isdigit():
            related = core.article(int(value))
            if related:
                related_articles.append(related)
        elif kind == "topic":
            topics.append(value)
        elif kind == "essay":
            themes.append(value)
        elif kind == "pyq":
            year, _, question = value.partition(" ")
            questions.append({"year": year, "question": question})

    return render_template(
        "connections.html",
        article=article,
        related_articles=related_articles,
        topics=topics,
        themes=themes,
        questions=questions,
    )
@app.post("/articles/<int:aid>/mcqs")
def mcqs(aid):
    core.article(aid) or abort(404)
    added = extras.make_mcqs(aid)

    with core.db() as c:
        rows = c.execute(
            """
            SELECT id, question, options
            FROM mcq
            WHERE article = ?
            ORDER BY id
            """,
            (aid,),
        ).fetchall()

    return jsonify(
        added=added,
        questions=[
            {
                "id": row["id"],
                "question": row["question"],
                "options": json.loads(row["options"]),
            }
            for row in rows
        ],
    )

@app.get("/")
def home():
    gs = request.args.get("gs", "")

    try:
        days = int(request.args.get("days", "30"))
    except ValueError:
        abort(400, description="Days must be an integer from 1 to 3650.")

    if not 1 <= days <= 3650:
        abort(400, description="Days must be an integer from 1 to 3650.")

    return render_template(
        "index.html", articles=core.articles(gs, days), gs=gs, days=days
    )

@app.get("/articles/<int:aid>")
def article(aid):
    a = core.article(aid) or abort(404)
    pyqs = core.match_pyqs(a["title"] + " " + a["summary"])
    return render_template_string("""<meta charset="utf-8">
<body style="font:16px/1.6 Georgia;max-width:44rem;margin:auto;padding:1rem">
<a href="/">Back</a><h2>{{a.title}}</h2><p>{{a.gs}}, {{a.published}}</p><p>{{a.summary}}</p>
<a href="{{a.link}}">Read source</a><h3>Related past questions</h3>
{% for q in pyqs %}<p>{{q.year}} {{q.gs}}: {{q.question}}</p>
{% else %}<p>No similar past question found.</p>{% endfor %}""", a=a, pyqs=pyqs)

@app.get("/articles/<int:aid>/quiz")
def article_quiz(aid):
    article = core.article(aid) or abort(404)
    return render_template("article_quiz.html", article=article)

@app.post("/chat")
def chat():
    payload = request.get_json(silent=True)
    question = payload.get("question") if isinstance(payload, dict) else None

    if not isinstance(question, str) or not question.strip():
        return jsonify(error="Send a question"), 400

    return jsonify(core.answer(question.strip()))

@app.post("/articles/<int:aid>/questions")
def questions(aid):
    a = core.article(aid) or abort(404)
    return jsonify(core.make_questions(a))

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
