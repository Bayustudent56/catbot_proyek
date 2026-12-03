"""Klasifikasi intent dengan machine learning: TF-IDF + Logistic Regression."""
import json
from pathlib import Path

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

FALLBACK_TAG = "fallback"


def load_training_data(intents_path="intents.json"):
    data = json.loads(Path(intents_path).read_text(encoding="utf-8"))
    texts, labels = [], []
    for intent in data["intents"]:
        for pattern in intent.get("patterns", []):
            texts.append(pattern)
            labels.append(intent["tag"])
    return texts, labels


class MLIntentClassifier:
    def __init__(self, threshold=0.30):
        self.threshold = threshold
        self.pipeline = Pipeline([
            ("tfidf", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True)),
            ("clf", LogisticRegression(C=10, max_iter=2000)),
        ])

    def fit(self, texts, labels):
        self.pipeline.fit(texts, labels)
        return self

    def predict(self, texts):
        probs = self.pipeline.predict_proba(texts)
        classes = self.pipeline.classes_
        out = []
        for row in probs:
            best = row.argmax()
            out.append(str(classes[best]) if row[best] >= self.threshold else FALLBACK_TAG)
        return out

    def save(self, path="model_intent.joblib"):
        joblib.dump(self, path)

    @staticmethod
    def load(path="model_intent.joblib"):
        return joblib.load(path)