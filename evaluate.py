"""Week 3-4: compare keyword and TF-IDF baselines. data/labelled.csv columns: text,gs"""
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
import core

d = pd.read_csv("data/labelled.csv")  # use gs=NONE for irrelevant news
xtr, xte, ytr, yte = train_test_split(d.text, d.gs, test_size=0.25, stratify=d.gs, random_state=1)
model = make_pipeline(TfidfVectorizer(), LogisticRegression(max_iter=1000)).fit(xtr, ytr)
keyword = [(core.classify(t) or ("NONE",))[0] for t in xte]
print("Keyword macro F1:", round(f1_score(yte, keyword, average="macro"), 3))
print("TF-IDF macro F1: ", round(f1_score(yte, model.predict(xte), average="macro"), 3))
