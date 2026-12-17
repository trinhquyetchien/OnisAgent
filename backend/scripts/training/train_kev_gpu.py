"""Train a 100-intent linear softmax candidate on CUDA, without CPU fallback.

TF-IDF extraction remains on CPU; the full optimization matrix, weights and
gradient updates are on GPU. Exports a CPU-compatible joblib pipeline.
"""
from __future__ import annotations

import json
import random
from collections import Counter
from pathlib import Path

import joblib
import numpy as np
import torch
import torch.nn.functional as F
from sklearn.metrics import accuracy_score, f1_score
from sklearn.pipeline import Pipeline

from src.models.kev.gpu_linear import GpuTrainedSoftmax
from src.models.kev.kev_pipeline import build_kev_pipeline

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "intent_100"
MODEL_OUT = ROOT / "models" / "checkpoints" / "kev" / "kev_intent_model_gpu_candidate.joblib"
REPORT_OUT = ROOT / "models" / "reports" / "kev_gpu_training.json"
SEED = 42


def load(path: Path):
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return [row["input"] for row in rows], [row["target"]["intent"] for row in rows]


def split_metrics(model, path: Path, old_labels: set[str]):
    texts, actual = load(path)
    predicted = model.predict(texts).tolist()
    indices_old = [i for i, label in enumerate(actual) if label in old_labels]
    indices_new = [i for i, label in enumerate(actual) if label not in old_labels]
    return {
        "count": len(actual),
        "accuracy": accuracy_score(actual, predicted),
        "macro_f1": f1_score(actual, predicted, average="macro", zero_division=0),
        "old_accuracy": accuracy_score([actual[i] for i in indices_old], [predicted[i] for i in indices_old]) if indices_old else None,
        "new_accuracy": accuracy_score([actual[i] for i in indices_new], [predicted[i] for i in indices_new]) if indices_new else None,
    }


def main() -> None:
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA is unavailable: refusing to label a CPU run as GPU training")
    torch.manual_seed(SEED)
    np.random.seed(SEED)
    random.seed(SEED)
    device = torch.device("cuda:0")
    gpu_name = torch.cuda.get_device_name(device)
    print(f"CUDA device: {gpu_name}; PyTorch: {torch.__version__}", flush=True)

    train_x, train_y = load(DATA / "kev_train.jsonl")
    for path in (ROOT / "data" / "expanded" / "llm_augmented_train.jsonl", DATA / "llm_augmented_41_train.jsonl"):
        xs, ys = load(path)
        train_x += xs
        train_y += ys
    val_x, val_y = load(DATA / "kev_val.jsonl")
    classes = sorted(set(train_y))
    if len(classes) != 100 or set(val_y) != set(classes):
        raise ValueError("Expected the complete 100-intent train and validation corpus")
    labels = {label: index for index, label in enumerate(classes)}
    old_labels = {label for label, _ in Counter(load(ROOT / "data" / "splits" / "kev_train.jsonl")[1]).items()}

    base = build_kev_pipeline()
    normalizer = base.named_steps["normalizer"]
    features = base.named_steps["features"]
    x_sparse = features.fit_transform(normalizer.transform(train_x))
    v_sparse = features.transform(normalizer.transform(val_x))
    print(f"Rows={x_sparse.shape[0]} features={x_sparse.shape[1]}", flush=True)
    x_gpu = torch.from_numpy(x_sparse.toarray().astype(np.float32, copy=False)).to(device)
    v_gpu = torch.from_numpy(v_sparse.toarray().astype(np.float32, copy=False)).to(device)
    y_gpu = torch.tensor([labels[y] for y in train_y], dtype=torch.long, device=device)
    vy_gpu = torch.tensor([labels[y] for y in val_y], dtype=torch.long, device=device)
    weights = torch.tensor([3.0 if y not in old_labels else 1.0 for y in train_y], dtype=torch.float32, device=device)

    layer = torch.nn.Linear(x_sparse.shape[1], len(classes), device=device)
    optimizer = torch.optim.AdamW(layer.parameters(), lr=0.03, weight_decay=0.001)
    best_accuracy = -1.0
    best_val_loss = float("inf")
    best_epoch = 0
    best_state = None
    patience = 15
    history = []
    for epoch in range(1, 101):
        layer.train()
        indices = torch.randperm(len(train_y), device=device)
        for batch in indices.split(512):
            logits = layer(x_gpu[batch])
            loss = (F.cross_entropy(logits, y_gpu[batch], reduction="none") * weights[batch]).mean()
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            optimizer.step()
        layer.eval()
        with torch.no_grad():
            val_logits = layer(v_gpu)
            val_accuracy = float((val_logits.argmax(1) == vy_gpu).float().mean().item())
            val_loss = float(F.cross_entropy(val_logits, vy_gpu).item())
        history.append({"epoch": epoch, "val_accuracy": val_accuracy, "val_loss": val_loss})
        if val_accuracy > best_accuracy + 1e-6 or (abs(val_accuracy - best_accuracy) <= 1e-6 and val_loss < best_val_loss):
            best_accuracy, best_val_loss, best_epoch = val_accuracy, val_loss, epoch
            best_state = {key: value.detach().cpu().numpy().copy() for key, value in layer.state_dict().items()}
        if epoch % 5 == 0 or epoch == 1:
            print(f"epoch={epoch} val_accuracy={val_accuracy:.4f} best={best_accuracy:.4f}", flush=True)
        if epoch - best_epoch >= patience:
            break
    assert best_state is not None
    classifier = GpuTrainedSoftmax(classes=classes, coef=best_state["weight"], intercept=best_state["bias"])
    model = Pipeline([("normalizer", normalizer), ("features", features), ("classifier", classifier)])
    report = {
        "gpu_name": gpu_name, "torch_version": torch.__version__, "cuda_runtime": torch.version.cuda,
        "cuda_max_memory_bytes": torch.cuda.max_memory_allocated(device),
        "device_used_for_optimizer": str(device), "train_rows": len(train_y), "features": x_sparse.shape[1],
        "best_epoch": best_epoch, "best_validation_accuracy": best_accuracy,
        "history": history,
        "validation": split_metrics(model, DATA / "kev_val.jsonl", old_labels),
        "test": split_metrics(model, DATA / "kev_test.jsonl", old_labels),
        "external_legacy": split_metrics(model, ROOT / "data" / "splits" / "external_eval_benchmark.jsonl", old_labels),
    }
    MODEL_OUT.parent.mkdir(parents=True, exist_ok=True)
    REPORT_OUT.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, MODEL_OUT, compress=3)
    REPORT_OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    for name in ("validation", "test", "external_legacy"):
        print(name, report[name], flush=True)
    print(f"Saved {MODEL_OUT} and {REPORT_OUT}", flush=True)


if __name__ == "__main__":
    main()
