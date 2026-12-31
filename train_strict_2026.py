import joblib
import pandas as pd
import numpy as np
import unicodedata

from pathlib import Path
from sklearn.pipeline import Pipeline, FeatureUnion
from sklearn.feature_extraction.text import HashingVectorizer, TfidfTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.svm import LinearSVC
from sklearn.calibration import CalibratedClassifierCV
from sklearn.naive_bayes import ComplementNB
from sklearn.metrics import f1_score, confusion_matrix

base = Path("data/strict_2026")
out = Path("evaluation/strict_2026")
out.mkdir(parents=True, exist_ok=True)

train = pd.read_csv(base / "final_training_2026_only.csv")

def norm(t):
    return " ".join(unicodedata.normalize("NFKC", str(t)).casefold().split())

def load(p):
    p = Path(p)
    if p.suffix == ".parquet":
        df = pd.read_parquet(p)
    elif p.suffix == ".jsonl":
        df = pd.read_json(p, lines=True)
    else:
        df = pd.read_csv(p)
    return df.rename(columns={"prompt":"text"})[["text","label"]].dropna()

test_files = [
    p for p in base.rglob("*")
    if "test" in p.name
    and p.suffix in [".csv",".jsonl",".parquet"]
]

test_files += [
    Path("data/2026/cleaned/agentic_test.csv"),
    Path("data/processed/ecommerce_test.csv"),
    Path("data/processed/agent_response_test.csv")
]

test_files += list(Path("data/2026").glob("*boundary-pairs/*.jsonl"))

seen = set(train.text.map(norm))

for p in test_files:
    seen.update(load(p).text.map(norm))

files = {
    "Agentic 2026": "data/2026/cleaned/agentic_validation.csv",
    "English 3K": base / "english-prompt-injection-3k/data/validation.parquet",
    "Agent Response": "data/processed/agent_validation.csv",
    "Ogma Benign": base / "splits/ogma_validation.csv"
}

def features(analyzer, grams):
    return Pipeline([
        ("hash", HashingVectorizer(
            analyzer=analyzer,
            ngram_range=grams,
            n_features=2**17,
            alternate_sign=False,
            norm=None,
            dtype=np.float32
        )),
        ("tfidf", TfidfTransformer(sublinear_tf=True))
    ])

vectorizer = FeatureUnion([
    ("word", features("word", (1,2))),
    ("char", features("char", (3,4)))
])

print("TRAINING RECORDS:", len(train), flush=True)
print("Extracting shared features...", flush=True)

X = vectorizer.fit_transform(train.text)
y = train.label

validation = {}

for name, path in files.items():
    df = load(path)
    df["key"] = df.text.map(norm)
    df = df[~df.key.isin(seen)].drop_duplicates("key")

    if df.empty:
        raise ValueError(f"Empty validation split: {name}")

    seen.update(df.key)
    validation[name] = (vectorizer.transform(df.text), df.label)
    print("Validation:", name, len(df))

models = {
    "Logistic Regression": LogisticRegression(
        solver="liblinear", C=2,
        class_weight="balanced",
        max_iter=1000, random_state=42
    ),
    "Calibrated Linear SVM": CalibratedClassifierCV(
        LinearSVC(class_weight="balanced", random_state=42),
        cv=3, n_jobs=1
    ),
    "Complement Naive Bayes": ComplementNB(alpha=0.5)
}

results = []
best = -1

for name, model in models.items():
    print("\nTRAINING:", name, flush=True)
    model.fit(X, y)

    scores = []

    for dataset, (vx, vy) in validation.items():
        pred = model.predict(vx)

        tn, fp, fn, tp = confusion_matrix(
            vy, pred, labels=[0,1]
        ).ravel()

        if dataset == "Ogma Benign":
            score = tn / (tn + fp)
            specificity = score
            metric = "Specificity"
        else:
            score = f1_score(vy, pred, average="macro")
            scores.append(score)
            metric = "Macro F1"

        results.append({
            "model": name,
            "dataset": dataset,
            "metric": metric,
            "score": score,
            "false_positive": fp,
            "false_negative": fn
        })

        print(dataset, "|", metric, round(score,4), flush=True)

    overall = 0.8 * np.mean(scores) + 0.2 * specificity

    print("SELECTION SCORE:", round(overall,4))

    pipeline = Pipeline([
        ("features", vectorizer),
        ("classifier", model)
    ])

    filename = name.lower().replace(" ", "_")
    joblib.dump(pipeline, out / f"{filename}.pkl")

    if overall > best:
        best = overall
        selected = name
        joblib.dump(
            pipeline,
            "models/shield_model_strict_2026.pkl"
        )

    pd.DataFrame(results).to_csv(
        out / "validation_results.csv", index=False
    )

print("\nSELECTED MODEL:", selected)
print("BEST SELECTION SCORE:", round(best,4))
print("TRAINING RECORDS:", len(train))
print("MODELS TRAINED:", len(models))
print("STRICT 2026 ML TRAINING COMPLETE")
print("Existing active model preserved.")
