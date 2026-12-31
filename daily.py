import truststore
truststore.inject_into_ssl()
import time
import core, extras

core.init()
extras.init()

def score(a):
    matches = core.match_pyqs(a["title"] + " " + a["summary"])
    return max((float(m["score"]) for m in matches), default=0)

with core.db() as c:
    done = {r["article"] for r in c.execute("SELECT article FROM mcq")}

skip = ("monetary penalty", "auction", "certificate of registration")
todo = [a for a in core.articles(days=1) if a["id"] not in done
        and not any(w in a["title"].lower() for w in skip)]
for a in sorted(todo, key=score, reverse=True)[:8]:
    try:
        print(a["title"], "->", extras.make_mcqs(a["id"]), "questions")
    except Exception as err:
        print("Failed:", a["id"], err)
    time.sleep(20)