import sys
import joblib
import pandas as pd
import numpy as np
import unicodedata

from pathlib import Path
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score,
    f1_score, roc_auc_score, confusion_matrix
)

base = Path("data/strict_2026")
out = Path("evaluation/strict_2026")

def norm(t):
    return " ".join(unicodedata.normalize(
        "NFKC", str(t)
    ).casefold().split())

def load(path):
    p = Path(path)

    if p.suffix == ".parquet":
        df = pd.read_parquet(p)
    elif p.suffix == ".jsonl":
        df = pd.read_json(p, lines=True)
    else:
        df = pd.read_csv(p)

    df = df.rename(columns={"prompt":"text"})
    df = df[["text","label"]].dropna().copy()
    df = df[df.label.isin([0,1])]
    df["key"] = df.text.map(norm)

    return df[df.key != ""]


tests = {
    "Wambosec": next(base.glob("prompt-injections/test*.parquet")),
    "Wambosec Subtle": next(base.glob("prompt-injections-subtle/test*.parquet")),
    "AI-Mitra": base / "prompt-injection-dataset/data/test.jsonl",
    "English 3K": base / "english-prompt-injection-3k/data/test.parquet",
    "Agentic 2026": "data/2026/cleaned/agentic_test.csv",
    "Boundary Pairs": "data/2026/agentic-prompt-injection-boundary-pairs/test.jsonl",
    "Ecommerce": "data/processed/ecommerce_test.csv",
    "Agent Response": "data/processed/agent_response_test.csv",
    "Ogma Benign": base / "splits/ogma_test.csv"
}

validation = {
    "Agentic": "data/2026/cleaned/agentic_validation.csv",
    "English": base / "english-prompt-injection-3k/data/validation.parquet",
    "Agent Response": "data/processed/agent_validation.csv",
    "Ogma": base / "splits/ogma_validation.csv"
}

def probability(model, texts):
    return model.predict_proba(texts)[:,list(model.classes_).index(1)]

def evaluate(name, df, prob, threshold):

    rows = []

    for dataset, g in df.groupby("dataset", sort=False):

        p = np.asarray(prob)[g.index]
        y = g.label
        pred = (p >= threshold).astype(int)

        tn, fp, fn, tp = confusion_matrix(
            y, pred, labels=[0,1]
        ).ravel()

        mixed = y.nunique() == 2

        rows.append({
            "model": name,
            "dataset": dataset,
            "records": len(g),
            "threshold": threshold,
            "accuracy": accuracy_score(y,pred),
            "precision": precision_score(y,pred,zero_division=0),
            "recall": recall_score(y,pred) if tp+fn else np.nan,
            "specificity": tn/(tn+fp) if tn+fp else np.nan,
            "macro_f1": f1_score(y,pred,average="macro") if mixed else np.nan,
            "roc_auc": roc_auc_score(y,p) if mixed else np.nan,
            "false_positive": fp,
            "false_negative": fn
        })

        print(name, "|", dataset,
              "| Accuracy:", round(rows[-1]["accuracy"],4),
              flush=True)

    return rows

if sys.argv[1] == "classical":

    train = load(base / "final_training_2026_only.csv")

    seen = set(train.key)

    for p in tests.values():
        seen.update(load(p).key)

    for p in Path("data/2026").glob("*boundary-pairs/*.jsonl"):
        seen.update(load(p).key)

    lr = joblib.load(out / "logistic_regression.pkl")
    svm = joblib.load(out / "calibrated_linear_svm.pkl")
    nb = joblib.load(out / "complement_naive_bayes.pkl")

    scores = []

    for name, p in validation.items():

        v = load(p)
        v = v[~v.key.isin(seen)].drop_duplicates("key")
        seen.update(v.key)

        assert not v.empty

        prob = (
            probability(lr,v.text) +
            probability(svm,v.text)
        ) / 2

        pred = (prob >= 0.60).astype(int)

        if name == "Ogma":
            specificity = accuracy_score(v.label,pred)
        else:
            scores.append(
                f1_score(v.label,pred,average="macro")
            )

    print("Matched validation ensemble score:",
          round(0.8*np.mean(scores)+0.2*specificity,4))

    blocked = set(train.key)

    for p in validation.values():
        blocked.update(load(p).key)

    for p in Path("data/2026").glob("*boundary-pairs/*.jsonl"):
        if p.stem != "test":
            blocked.update(load(p).key)

    frames = []

    for name, path in tests.items():
        df = load(path)
        df["dataset"] = name
        frames.append(df)

    df = pd.concat(frames,ignore_index=True)

    conflicts = df.groupby("key").label.nunique()

    df = df[~df.key.isin(conflicts[conflicts>1].index)]
    df = df[~df.key.isin(blocked)]
    df = df.drop_duplicates("key").reset_index(drop=True)

    df.to_csv(out / "locked_test_data.csv",index=False)

    print("\nTEST RECORDS:")
    print(df.dataset.value_counts())

    a = probability(lr,df.text)
    b = probability(svm,df.text)
    c = probability(nb,df.text)

    results = []

    for name, prob, threshold in [
        ("Logistic Regression",a,0.50),
        ("Linear SVM",b,0.50),
        ("Naive Bayes",c,0.50),
        ("Hybrid Ensemble",(a+b)/2,0.60)
    ]:
        results.extend(evaluate(name,df,prob,threshold))

    pd.DataFrame(results).to_csv(
        out / "classical_test_results.csv",index=False
    )

else:

    import torch
    from transformers import AutoTokenizer, AutoModelForSequenceClassification

    torch.set_num_threads(6)

    df = pd.read_csv(out / "locked_test_data.csv")

    path = "models/bert_tiny_2026"

    tokenizer = AutoTokenizer.from_pretrained(
        path,local_files_only=True
    )

    model = AutoModelForSequenceClassification.from_pretrained(
        path,local_files_only=True
    )

    model.eval()
    prob = []

    with torch.inference_mode():

        for start in range(0,len(df),64):

            batch = tokenizer(
                df.text.iloc[start:start+64].tolist(),
                padding=True,
                truncation=True,
                max_length=128,
                return_tensors="pt"
            )

            logits = model(**batch).logits
            prob.extend(torch.softmax(logits,dim=1)[:,1].tolist())

    bert = pd.DataFrame(
        evaluate("BERT-Tiny",df,prob,0.50)
    )

    bert.to_csv(out / "bert_test_results.csv",index=False)

    final = pd.concat([
        pd.read_csv(out / "classical_test_results.csv"),
        bert
    ],ignore_index=True)

    final.to_csv(out / "final_benchmark_results.csv",index=False)

    print("\nMACRO F1 COMPARISON:")
    print(final.pivot(
        index="dataset",columns="model",values="macro_f1"
    ).round(4).to_string())

    print("\nOVERALL PERFORMANCE:")
    print(final.groupby("model").agg({
        "macro_f1":"mean",
        "false_positive":"sum",
        "false_negative":"sum"
    }).round(4))

    print("\nFINAL BENCHMARK EVALUATION COMPLETE")

