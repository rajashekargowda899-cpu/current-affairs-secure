# CurrentAffairs Intelligence

## Run
    pip install -r requirements.txt
    python collect.py      # after adding feeds to data/feeds.txt
    python app.py          # http://localhost:5000
    python -m pytest
Docker: `docker build -t ca . && docker run -p 5000:5000 -v "$PWD/data:/app/data" ca`
Optional LLM: set LLM_URL (chat completions endpoint), LLM_KEY, LLM_MODEL.

## Status
Working baseline: RSS collection, exact-title duplicate removal, keyword filtering and GS
classification, TF-IDF PYQ matching, article search chat, daily/weekly/monthly views.
Needs an LLM key: question generation, written answers, Hindi queries.

## To do
- Replace the SAMPLE rows in data/pyq.csv with real past questions
- Label ~200 articles in data/labelled.csv and run evaluate.py
- Multilingual embeddings for Hindi and PYQ matching
- Visual graph view
- Scheduling, deployment, user testing

## Added
Essay tags and graph links, checked MCQ bank, spaced revision at /revise, CI, docs/plan.md.
Multilingual search: pip install sentence-transformers, set EMBED_MODEL.
One shared revision history for all users.

## Login and limits
Set APP_PASSWORD (any username). 10 POSTs a minute, 200 a day, shared. Limits reset on restart.
