"""Train a candidate Kev classifier on the versioned 59-intent corpus.

Keeps the active checkpoint untouched. Reports validation, test, external and
per-label metrics; only a reviewed candidate should be promoted to runtime.
"""
from __future__ import annotations

import hashlib
import os
import json
from collections import Counter
from pathlib import Path

import joblib
from sklearn.metrics import accuracy_score, classification_report, f1_score

from src.models.kev.kev_pipeline import build_kev_pipeline

ROOT = Path(__file__).resolve().parents[2]
DATASET = os.getenv("KEV_DATASET", "expanded")
if DATASET not in {"expanded", "intent_100"}:
    raise ValueError("KEV_DATASET must be expanded or intent_100")
DATA = ROOT / "data" / DATASET
RUN = os.getenv("KEV_RUN", "v2")
NEW_REPEAT = int(os.getenv("KEV_NEW_REPEAT", "1"))
OLD_CAP = int(os.getenv("KEV_OLD_CAP", "0"))
USE_SYNTHETIC = os.getenv("KEV_USE_SYNTHETIC", "0") == "1"
OUT = ROOT / "models" / "checkpoints" / "kev" / f"kev_intent_model_{RUN}.joblib"
REPORT = ROOT / "models" / "reports" / f"kev_expanded_metrics_{RUN}.json"
EXTERNAL = ROOT / "data" / "splits" / "external_eval_benchmark.jsonl"


def load(path: Path) -> tuple[list[str], list[str]]:
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return [r["input"] for r in rows], [r["target"]["intent"] for r in rows]


def metrics(model, path: Path, old_labels: set[str], new_labels: set[str]) -> dict:
    texts, actual = load(path)
    predicted = model.predict(texts).tolist()
    result = {
        "count": len(actual),
        "accuracy": accuracy_score(actual, predicted),
        "macro_f1": f1_score(actual, predicted, average="macro", zero_division=0),
        "classification_report": classification_report(actual, predicted, output_dict=True, zero_division=0),
    }
    for name, labels in (("old", old_labels), ("new", new_labels)):
        indices = [i for i,label in enumerate(actual) if label in labels]
        if indices:
            result[f"{name}_count"] = len(indices)
            result[f"{name}_accuracy"] = accuracy_score([actual[i] for i in indices], [predicted[i] for i in indices])
    result["errors"] = [
        {"text": texts[i], "expected": actual[i], "predicted": predicted[i]}
        for i in range(len(actual)) if actual[i] != predicted[i]
    ][:100]
    return result


def main() -> None:
    paths = {part: DATA / f"kev_{part}.jsonl" for part in ("train", "val", "test")}
    data = {part: load(path) for part,path in paths.items()}
    labels = {part: set(y) for part,(_,y) in data.items()}
    if not (labels["train"] == labels["val"] == labels["test"]):
        raise ValueError("All labels must be present in each split")
    expansion = DATA / ("intent_100_additions.jsonl" if DATASET == "intent_100" else "intent_expansion_only.jsonl")
    _, new_y = load(expansion)
    new_labels = set(new_y)
    if DATASET == "intent_100":
        _, prior_new_y = load(ROOT / "data" / "expanded" / "intent_expansion_only.jsonl")
        new_labels.update(prior_new_y)
    old_labels = labels["train"] - new_labels
    hashes = {
        part: {hashlib.sha256(text.casefold().strip().encode()).hexdigest() for text in texts}
        for part,(texts,_) in data.items()
    }
    if any(hashes[a] & hashes[b] for a,b in (("train","val"),("train","test"),("val","test"))):
        raise ValueError("Exact input leakage across splits")
    if NEW_REPEAT < 1 or NEW_REPEAT > 10:
        raise ValueError("KEV_NEW_REPEAT must be between 1 and 10")
    x_train, y_train = data["train"]
    synthetic_count = 0
    if USE_SYNTHETIC:
        synthetic_path = ROOT / "data" / "expanded" / "llm_augmented_train.jsonl"
        x_synthetic, y_synthetic = load(synthetic_path)
        if DATASET == "intent_100":
            extra_x, extra_y = load(DATA / "llm_augmented_41_train.jsonl")
            x_synthetic += extra_x
            y_synthetic += extra_y
        if not set(y_synthetic) <= new_labels:
            raise ValueError("Synthetic data contains a label outside the expansion")
        synthetic_hashes = {hashlib.sha256(text.casefold().strip().encode()).hexdigest() for text in x_synthetic}
        if synthetic_hashes & (hashes["val"] | hashes["test"]):
            raise ValueError("Synthetic input leakage into validation or test")
        x_train = x_train + x_synthetic
        y_train = y_train + y_synthetic
        synthetic_count = len(x_synthetic)
    per_label = Counter()
    expanded = []
    for x, y in zip(x_train, y_train):
        if y in old_labels and OLD_CAP and per_label[y] >= OLD_CAP:
            continue
        per_label[y] += 1
        expanded.extend([(x, y)] * (NEW_REPEAT if y in new_labels else 1))
    x_fit, y_fit = zip(*expanded)
    print(f"Training {len(labels['train'])} labels on {len(x_train)} unique rows ({len(x_fit)} weighted rows)", flush=True)
    model = build_kev_pipeline()
    model.fit(x_fit, y_fit)
    report = {
        "labels": len(labels["train"]),
        "old_labels": len(old_labels),
        "new_labels": len(new_labels),
        "train_count": len(data["train"][0]),
        "new_repeat": NEW_REPEAT,
        "old_cap": OLD_CAP,
        "synthetic_count": synthetic_count,
        "counts_per_class_train": dict(Counter(data["train"][1])),
        "validation": metrics(model, paths["val"], old_labels, new_labels),
        "test": metrics(model, paths["test"], old_labels, new_labels),
        "external_legacy": metrics(model, EXTERNAL, old_labels, new_labels),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, OUT)
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    for name in ("validation", "test", "external_legacy"):
        r=report[name]
        print(f"{name}: n={r['count']} accuracy={r['accuracy']:.4f} macro_f1={r['macro_f1']:.4f} old={r.get('old_accuracy',0):.4f} new={r.get('new_accuracy',0):.4f}", flush=True)
    print(f"Candidate: {OUT}; metrics: {REPORT}", flush=True)


if __name__ == "__main__":
    main()
