import os, re, csv, html, truststore
truststore.inject_into_ssl()
import feedparser, requests

path = "data/labelled.csv"
old = set()
if os.path.exists(path):
    with open(path, encoding="utf-8-sig") as f:
        old = {r["text"] for r in csv.DictReader(f)}

new = []
for url in open("data/feeds.txt", encoding="utf-8"):
    url = url.strip()
    if not url or url.startswith("#"):
        continue
    r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
    for e in feedparser.parse(r.content).entries:
        text = e.get("title", "") + ". " + e.get("summary", "")
        text = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", text)).split())
        if text not in old:
            old.add(text)
            new.append([text, ""])

fresh = not os.path.exists(path)
with open(path, "a", newline="", encoding="utf-8-sig" if fresh else "utf-8") as f:
    w = csv.writer(f)
    if fresh:
        w.writerow(["text", "gs"])
    w.writerows(new)
print("Added", len(new), "rows")