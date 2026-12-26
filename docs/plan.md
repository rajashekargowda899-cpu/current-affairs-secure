# 12-week checklist
Code = provided as a baseline. You = your work.
- [ ] W1 Setup: run it, push to GitHub (You)
- [ ] W2 Collection: add feeds; schedule `python collect.py` daily with cron (Code + You)
- [ ] W3-4 Label 200 articles in data/labelled.csv, run evaluate.py (You)
- [ ] W5 Real PYQs in data/pyq.csv; try EMBED_MODEL; record top-3 hit rate (You)
- [ ] W6 Knowledge graph: review links (Code)
- [ ] W7 Check 50 generated MCQs by hand (You)
- [ ] W8 Test 30 questions each in Hindi and English (You)
- [ ] W9 Revision page (Code)
- [ ] W10 Docker build, CI passing (Code + You)
- [ ] W11 Deploy, 5-10 testers. Add login, rate limits and separate user progress first (You)
- [ ] W12 README results, diagram, screenshots, demo video (You)

## Flow
News -> filter and classify -> SQLite -> PYQ match / graph / chat / MCQs -> revision
