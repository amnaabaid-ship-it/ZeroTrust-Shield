import time
import torch
import pandas as pd
import numpy as np
import unicodedata

from pathlib import Path
from transformers import (
    AutoTokenizer,
    AutoModelForSequenceClassification,
    get_linear_schedule_with_warmup
)
from torch.utils.data import DataLoader, TensorDataset
from sklearn.metrics import f1_score, accuracy_score

torch.manual_seed(42)
torch.set_num_threads(6)

base = Path("data/strict_2026")
out = Path("evaluation/strict_2026")
out.mkdir(parents=True, exist_ok=True)

train = pd.read_csv(base / "final_training_2026_only.csv")

def norm(t):
    return " ".join(unicodedata.normalize(
        "NFKC", str(t)
    ).casefold().split())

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

test_files += list(
    Path("data/2026").glob("*boundary-pairs/*.jsonl")
)

seen = set(train.text.map(norm))

for p in test_files:
    seen.update(load(p).text.map(norm))

files = {
    "Agentic": "data/2026/cleaned/agentic_validation.csv",
    "English": base / "english-prompt-injection-3k/data/validation.parquet",
    "Agent Response": "data/processed/agent_validation.csv",
    "Ogma": base / "splits/ogma_validation.csv"
}

name = "google/bert_uncased_L-2_H-128_A-2"

tokenizer = AutoTokenizer.from_pretrained(
    name, local_files_only=True
)

model = AutoModelForSequenceClassification.from_pretrained(
    name, num_labels=2, local_files_only=True
)

def loader(df, shuffle=False):
    x = tokenizer(
        df.text.tolist(),
        padding="max_length",
        truncation=True,
        max_length=128,
        return_tensors="pt"
    )

    ds = TensorDataset(
        x["input_ids"],
        x["attention_mask"],
        torch.tensor(df.label.tolist(), dtype=torch.long)
    )

    return DataLoader(ds, batch_size=32, shuffle=shuffle)

print("TRAINING RECORDS:", len(train), flush=True)
print("Tokenizing training data...", flush=True)

training = loader(train, True)
validation = {}

for name, p in files.items():
    df = load(p)
    df["key"] = df.text.map(norm)
    df = df[~df.key.isin(seen)].drop_duplicates("key")
    if df.empty:
        raise ValueError("Empty validation: " + name)

    seen.update(df.key)
    validation[name] = loader(df)
    print("Validation:", name, len(df))

epochs = 3

optimizer = torch.optim.AdamW(
    model.parameters(), lr=5e-5
)

total_steps = epochs * len(training)

scheduler = get_linear_schedule_with_warmup(
    optimizer,
    num_warmup_steps=int(total_steps * 0.05),
    num_training_steps=total_steps
)

best = -1
records = []
started = time.perf_counter()

for epoch in range(1, epochs + 1):

    model.train()
    losses = []

    print("\nEPOCH:", epoch, "/", epochs, flush=True)

    for step, (ids, mask, labels) in enumerate(training, 1):

        optimizer.zero_grad(set_to_none=True)

        result = model(
            input_ids=ids,
            attention_mask=mask,
            labels=labels
        )

        result.loss.backward()

        torch.nn.utils.clip_grad_norm_(
            model.parameters(), 1.0
        )

        optimizer.step()
        scheduler.step()

        losses.append(result.loss.item())

        if step % 100 == 0 or step == len(training):
            print(
                "Batch:", step, "/", len(training),
                "| Loss:", round(np.mean(losses[-100:]),4),
                flush=True
            )

    model.eval()
    scores = []

    for name, batches in validation.items():

        pred, actual = [], []

        with torch.inference_mode():
            for ids, mask, labels in batches:

                logits = model(
                    input_ids=ids,
                    attention_mask=mask
                ).logits

                pred.extend(logits.argmax(1).tolist())
                actual.extend(labels.tolist())

        if name == "Ogma":
            specificity = accuracy_score(actual, pred)
            score = specificity
            metric = "Specificity"
        else:
            score = f1_score(actual, pred, average="macro")
            scores.append(score)
            metric = "Macro F1"

        records.append({
            "epoch": epoch,
            "dataset": name,
            "metric": metric,
            "score": score,
            "training_loss": np.mean(losses)
        })

        print(name, "|", metric, round(score,4))

    overall = 0.8*np.mean(scores) + 0.2*specificity

    print("SELECTION SCORE:", round(overall,4))

    if overall > best:
        best = overall
        best_epoch = epoch

        model.save_pretrained("models/bert_tiny_2026")
        tokenizer.save_pretrained("models/bert_tiny_2026")

        print("BEST CHECKPOINT SAVED")

    pd.DataFrame(records).to_csv(
        out / "bert_validation.csv", index=False
    )

print("\nBEST EPOCH:", best_epoch)
print("BEST SELECTION SCORE:", round(best,4))
print("TRAINING RECORDS:", len(train))
print("TOTAL SECONDS:", round(time.perf_counter()-started,2))
print("FULL TRANSFORMER TRAINING COMPLETE")
