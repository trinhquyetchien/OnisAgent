"""Evaluate the optional 100-intent disambiguation layer."""
from __future__ import annotations

import json
import os
from pathlib import Path

import joblib
from sklearn.metrics import accuracy_score, f1_score

from src.models.kev.intent_rules_100 import resolve_100_intent

ROOT = Path(__file__).resolve().parents[2]
MODEL = ROOT / "models" / "checkpoints" / "kev" / os.getenv("KEV_MODEL", "kev_intent_model_v100_balanced.joblib")
DATA = ROOT / "data" / "intent_100"


def main():
    model = joblib.load(MODEL)
    report = {}
    old_labels = {json.loads(line)["target"]["intent"] for line in (ROOT / "data" / "splits" / "kev_train.jsonl").read_text(encoding="utf-8").splitlines()}
    for split in ("val", "test", "external_legacy"):
        path = DATA / f"kev_{split}.jsonl" if split != "external_legacy" else ROOT / "data" / "splits" / "external_eval_benchmark.jsonl"
        rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
        texts = [row["input"] for row in rows]
        true = [row["target"]["intent"] for row in rows]
        base = model.predict(texts).tolist()
        resolved = [resolve_100_intent(text) or predicted for text, predicted in zip(texts, base)]
        changes = [(text, actual, original, final) for text, actual, original, final in zip(texts, true, base, resolved) if original != final]
        report[split] = {
            "count": len(rows), "base_accuracy": accuracy_score(true, base),
            "resolved_accuracy": accuracy_score(true, resolved),
            "resolved_macro_f1": f1_score(true, resolved, average="macro", zero_division=0),
            "changed": len(changes),
            "fixed": sum(actual == final for _, actual, original, final in changes if actual != original),
            "broken": sum(actual == original for _, actual, original, final in changes if actual != final),
            "old_accuracy": accuracy_score([label for label in true if label in old_labels], [pred for label, pred in zip(true, resolved) if label in old_labels]),
            "new_accuracy": accuracy_score([label for label in true if label not in old_labels], [pred for label, pred in zip(true, resolved) if label not in old_labels]) if any(label not in old_labels for label in true) else None,
        }
        print(split, report[split], flush=True)
    output = ROOT / "models" / "reports" / f"kev_100_rules_{MODEL.stem}.json"
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
