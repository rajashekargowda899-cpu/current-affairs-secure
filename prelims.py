import csv, os
from flask import Blueprint, render_template_string

bp = Blueprint("prelims", __name__)

PAGE = """<!doctype html><meta charset="utf-8"><title>Prelims practice</title>
<body style="font:16px/1.6 Georgia;max-width:44rem;margin:auto;padding:1rem">
<h1>Prelims practice</h1><p><a href="/">Back to news</a></p>
<h3 id="score"></h3><div id="list"></div>
<script>
let right = 0, done = 0;
for (const r of {{ rows|tojson }}) {
  const box = document.createElement('section'), q = document.createElement('p'), out = document.createElement('p');
  q.style.whiteSpace = 'pre-line';
  q.textContent = r.year + ': ' + r.question;
  box.append(q);
  for (const k of ['a','b','c','d']) {
    const b = document.createElement('button');
    b.style.display = 'block';
    b.textContent = '(' + k + ') ' + r[k];
    b.onclick = () => {
      box.querySelectorAll('button').forEach(x => x.disabled = true);
      const key = r.answer.trim().toLowerCase();
      done++; if (k === key) right++;
      out.textContent = k === key ? 'Correct' : 'Wrong. Answer: (' + key + ')';
      score.textContent = 'Score: ' + right + '/' + done;
    };
    box.append(b);
  }
  box.append(out); list.append(box);
}
</script>"""

@bp.get("/prelims")
def practice():
    rows = []
    if os.path.exists("data/prelims.csv"):
        with open("data/prelims.csv", encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
    return render_template_string(PAGE, rows=rows)
