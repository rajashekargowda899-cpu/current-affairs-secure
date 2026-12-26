from flask import Flask, jsonify, render_template, request, abort
import core, extras, security

app = Flask(__name__)
app.before_request(security.check)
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
    choice = (request.get_json(silent=True) or {}).get("choice")
    return jsonify(extras.grade(mid, choice) or abort(404))

@app.get("/articles/<int:aid>/graph")
def graph(aid):
    core.article(aid) or abort(404)
    return jsonify(extras.graph(aid))

@app.post("/articles/<int:aid>/mcqs")
def mcqs(aid):
    core.article(aid) or abort(404)
    return jsonify(added=extras.make_mcqs(aid))

@app.get("/")
def home():
    gs = request.args.get("gs", "")
    days = request.args.get("days", 30, type=int)
    return render_template("index.html", articles=core.articles(gs, days), gs=gs, days=days)

@app.get("/articles/<int:aid>")
def article(aid):
    a = core.article(aid) or abort(404)
    return jsonify(a | {"pyqs": core.match_pyqs(a["title"] + " " + a["summary"])})

@app.post("/chat")
def chat():
    q = (request.get_json(silent=True) or {}).get("question", "").strip()
    if not q:
        return jsonify(error="Send a question"), 400
    return jsonify(core.answer(q))

@app.post("/articles/<int:aid>/questions")
def questions(aid):
    a = core.article(aid) or abort(404)
    return jsonify(core.make_questions(a))

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
