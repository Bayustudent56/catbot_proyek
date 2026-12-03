"""Bandingkan akurasi mesin aturan vs model ML pada set kalimat uji yang sama."""
import csv
import re
import sys

from sklearn.metrics import accuracy_score, classification_report, f1_score

from chatbot_engine import ChatbotEngine
from ml_intent import MLIntentClassifier, load_training_data


def norm(text):
    return " ".join(re.sub(r"[^a-z0-9\s]", " ", text.lower()).split())


def load_test(path):
    with open(path, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    return [r["kalimat"] for r in rows], [r["label"].strip() for r in rows]


def main(test_path="data/test_set.csv"):
    X_test, y_true = load_test(test_path)
    X_train, y_train = load_training_data("intents.json")

    seen = {norm(t) for t in X_train}
    leaked = [t for t in X_test if norm(t) in seen]
    if leaked:
        print(f"PERINGATAN: {len(leaked)} kalimat uji sama dengan pola latih:")
        for t in leaked:
            print("  -", t)

    engine = ChatbotEngine("intents.json")
    rule_pred = [engine.respond(t)["tag"] for t in X_test]

    model = MLIntentClassifier().fit(X_train, y_train)
    ml_pred = model.predict(X_test)

    print(f"\nJumlah kalimat uji : {len(X_test)}")
    print(f"Jumlah data latih  : {len(X_train)} pola, {len(set(y_train))} intent\n")
    print(f"{'Metode':22}{'Akurasi':>10}{'Macro-F1':>10}")
    for name, pred in (("Mesin aturan", rule_pred), ("ML (TF-IDF + LogReg)", ml_pred)):
        acc = accuracy_score(y_true, pred)
        f1 = f1_score(y_true, pred, average="macro", zero_division=0)
        print(f"{name:22}{acc:>10.3f}{f1:>10.3f}")

    for name, pred in (("MESIN ATURAN", rule_pred), ("ML", ml_pred)):
        print(f"\n=== Laporan per intent: {name} ===")
        print(classification_report(y_true, pred, zero_division=0))

    print("=== Kalimat yang salah diprediksi ===")
    for t, gold, r, m in zip(X_test, y_true, rule_pred, ml_pred):
        if r != gold or m != gold:
            print(f"- {t!r}\n    benar={gold} | aturan={r}{' X' if r != gold else ''} | ml={m}{' X' if m != gold else ''}")


if __name__ == "__main__":
    main(*sys.argv[1:])