import truststore
truststore.inject_into_ssl()
import json, re, time
import pandas as pd
import core

d = pd.read_csv("data/labelled.csv", encoding="utf-8-sig")
d.columns = ["text", "gs"] + list(d.columns[2:])
d = d[["text", "gs"]]
d["gs"] = d["gs"].astype(object)
valid = {"GS-I", "GS-II", "GS-III", "GS-IV", "NONE"}

todo = [i for i in d.index if d.at[i, "gs"] not in valid]
for start in range(0, len(todo), 10):
    ids = todo[start:start + 10]
    items = "\n".join(f"{n}. {d.at[i, 'text'][:300]}" for n, i in enumerate(ids))
    raw = core.llm(
        "Label each news item for UPSC: GS-I (history, society, geography), "
        "GS-II (polity, governance, international relations), GS-III (economy, "
        "environment, science, security, disasters), GS-IV (ethics), or NONE "
        "(routine, sports, party politics). Return only a JSON list of labels "
        "in order.\n" + items)
    try:
        labels = json.loads(re.search(r"\[.*\]", raw, re.S).group())
        assert len(labels) == len(ids) and set(labels) <= valid
        d.loc[ids, "gs"] = labels
        d.to_csv("data/labelled.csv", index=False, encoding="utf-8-sig")
        print("Labelled", start + len(ids), "of", len(todo))
    except Exception:
        print("Batch failed, run the script again later")
    time.sleep(15)