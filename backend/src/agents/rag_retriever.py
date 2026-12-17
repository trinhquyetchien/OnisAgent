"""Local retrieval over intent examples and the current intent catalog."""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


BACKEND_ROOT = Path(__file__).resolve().parents[2]
REPOSITORY_ROOT = BACKEND_ROOT.parent


class IntentRetriever:
    def __init__(self, documents: list[dict[str, Any]]) -> None:
        if not documents:
            raise ValueError("RAG index has no documents.")
        self.documents = documents
        self.vectorizer = TfidfVectorizer(
            analyzer="char",
            ngram_range=(2, 4),
            strip_accents="unicode",
            sublinear_tf=True,
            max_features=40000,
        )
        self.matrix = self.vectorizer.fit_transform(
            [str(document["content"]) for document in documents]
        )

    def retrieve(self, query: str, limit: int = 5) -> list[dict[str, Any]]:
        if not query.strip():
            return []
        query_vector = self.vectorizer.transform([query])
        scores = cosine_similarity(query_vector, self.matrix).ravel()
        ranked = scores.argsort()[::-1]
        return [
            {**self.documents[int(index)], "score": round(float(scores[index]), 4)}
            for index in ranked[:limit]
            if scores[index] > 0
        ]


@lru_cache(maxsize=1)
def get_intent_retriever() -> IntentRetriever:
    corpus = BACKEND_ROOT / "data/intent_100/kev_train.jsonl"
    catalog = REPOSITORY_ROOT / "docs/backend/intent-catalog-current.md"
    documents: list[dict[str, Any]] = []
    with corpus.open(encoding="utf-8") as handle:
        for line in handle:
            row = json.loads(line)
            documents.append(
                {
                    "source": "kev_intent_example",
                    "intent": row["target"]["intent"],
                    "content": row["input"],
                    "slots": row["target"].get("slots", {}),
                }
            )
    if catalog.exists():
        with catalog.open(encoding="utf-8") as handle:
            for line in handle:
                if line.startswith("| `"):
                    documents.append(
                        {
                            "source": "intent_catalog",
                            "intent": "",
                            "content": line.strip(),
                        }
                    )
    return IntentRetriever(documents)
