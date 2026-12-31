"""Zero Trust Shield | Extra viva demonstration for topics 7 and 8.

Place this file next to hybrid_ai.py. Run with: python viva_demo.py
Reproduces the earlier augmentation and LR retraining in memory.
Uses saved BERT scores. Does not modify datasets or model files.
"""
from pathlib import Path
import unicodedata

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import HashingVectorizer, TfidfTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, f1_score
from sklearn.pipeline import FeatureUnion, Pipeline

ROOT = Path(__file__).resolve().parent
EVAL = ROOT / "evaluation" / "strict_2026"
TOPICS = "return|refund|exchange|credential|password|login details|secret key"


def key(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def augment(train):
    # Topic 8. Change only punctuation. Each copy keeps its original label.
    selected = train[train.text.str.contains(TOPICS, case=False)].copy()
    plain = selected.copy()
    plain["text"] = selected.text.str.rstrip().str.rstrip("?.")
    question = plain.copy()
    question["text"] = plain.text + "?"
    combined = pd.concat([train, plain, question], ignore_index=True)
    return combined.drop_duplicates("text", ignore_index=True)


def features(analyzer, grams):
    return Pipeline([
        ("hash", HashingVectorizer(analyzer=analyzer, ngram_range=grams,
                 n_features=2**17, alternate_sign=False, norm=None, dtype=np.float32)),
        ("tfidf", TfidfTransformer(sublinear_tf=True)),
    ])


def retrain_lr(data):
    # Same word and character features as train_strict_2026.py.
    vectorizer = FeatureUnion([
        ("word", features("word", (1, 2))),
        ("char", features("char", (3, 4))),
    ])
    model = Pipeline([
        ("features", vectorizer),
        ("classifier", LogisticRegression(solver="liblinear", C=2,
                       class_weight="balanced", max_iter=1000, random_state=42)),
    ])
    # Give the selected topics more influence during this training run.
    relevant = data.text.str.contains(TOPICS, case=False)
    weights = np.where(relevant, 3.0, 1.0)
    model.fit(data.text, data.label, classifier__sample_weight=weights)
    return model


def show_result(name, actual, predicted):
    tn, fp, fn, tp = confusion_matrix(actual, predicted, labels=[0, 1]).ravel()
    recall = tp / (tp + fn)
    accuracy = (tp + tn) / len(actual)
    macro_f1 = f1_score(actual, predicted, average="macro")
    print(f"{name:<11}{tp:>6}{fn:>6}{fp:>6}{tn:>6}"
          f"{recall:>10.2%}{accuracy:>11.2%}{macro_f1:>11.2%}")


def main():
    train = pd.read_csv(ROOT / "data/strict_2026/final_training_2026_only.csv")
    test = pd.read_csv(EVAL / "locked_test_data.csv")
    saved = pd.read_csv(EVAL / "hybrid_test_predictions.csv")
    if not test.equals(saved[test.columns]) or not saved.bert_risk.between(0, 1).all():
        raise ValueError("Check that both evaluation CSVs come from the same project run.")

    print("DATA  |  0 = Normal, 1 = Malicious")
    print(train.dataset.value_counts().to_string())
    print(f"Training: {len(train):,} messages, {train.dataset.nunique()} sources")
    print(f"Benchmark: {len(test):,} messages, {test.dataset.nunique()} sources")
    test_keys = set(test.text.map(key))
    print("Exact overlap before augmentation:", len(set(train.text.map(key)) & test_keys))

    augmented = augment(train)
    overlap = len(set(augmented.text.map(key)) & test_keys)
    print("\nTOPIC 8  |  Augmentation and LR retraining")
    print(f"{len(train):,} + {len(augmented) - len(train):,} = {len(augmented):,}")
    print("Exact overlap after augmentation:", overlap)
    if overlap:
        raise ValueError("The training and benchmark files share messages.")
    print("Training LR in memory. No files will be changed.", flush=True)
    model = retrain_lr(augmented)

    # Topics 6 and 7. Only text is given to the classifier for prediction.
    lr_risk = model.predict_proba(test.text)[:, list(model.classes_).index(1)]
    bert_risk = saved.bert_risk.to_numpy()
    lr_flag = lr_risk >= 0.60
    bert_flag = bert_risk >= 0.50
    hybrid_flag = lr_flag | bert_flag  # Per-message OR, as in hybrid_ai.py.

    print("\nTOPIC 7  |  Retrained LR and saved BERT-Tiny scores")
    print("Model          TP    FN    FP    TN    Recall   Accuracy   Macro F1")
    show_result("LR", test.label, lr_flag)
    show_result("BERT-Tiny", test.label, bert_flag)
    show_result("Hybrid OR", test.label, hybrid_flag)
    print("FN = malicious messages missed. FP = normal messages flagged.")

    examples = np.flatnonzero((test.label.to_numpy() == 1) & lr_flag & ~bert_flag)
    if examples.size:
        i = examples[0]
        print(f"\nExample, benchmark record {i + 1} (counting rows without header)")
        print(f"LR {lr_risk[i]:.2%} | BERT {bert_risk[i]:.2%} | Hybrid: Malicious")


if __name__ == "__main__":
    if not (ROOT / "data/strict_2026/final_training_2026_only.csv").is_file():
        raise SystemExit("Place viva_demo.py next to hybrid_ai.py in the extracted project folder.")
    main()
