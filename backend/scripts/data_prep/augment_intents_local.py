"""Generate extra training-only Vietnamese paraphrases with a local Ollama model.

Outputs are synthetic and should be reviewed before use. Validation/test seed
families are excluded from prompts. This script never edits the source splits.
"""
from __future__ import annotations

import json
from pathlib import Path

import httpx

from scripts.data_prep.build_intent_expansion import OUTPUT, REASONING, SEEDS, key, read_jsonl, write_jsonl

MODEL = "qwen2.5:3b"
URL = "http://127.0.0.1:11435/api/chat"
DEST = OUTPUT / "llm_augmented_train.jsonl"


def main() -> None:
    known = {key(row["input"]) for part in ("train", "val", "test") for row in read_jsonl(OUTPUT / f"kev_{part}.jsonl")}
    results = []
    with httpx.Client(timeout=90) as client:
        for label, block in SEEDS.items():
            examples = [x.strip() for x in block.strip().splitlines()][:6]
            prompt = (
                "Hãy viết đúng 22 cách nói tiếng Việt tự nhiên khác nhau cho ý định "
                f"{label}. Chỉ dùng đúng ý định này, không đổi từ hỏi thông tin sang ghi dữ liệu. "
                "Bao gồm ngôn ngữ đời thường, câu thiếu dấu câu, cách nói ngắn và dài. "
                "Không chép nguyên văn ví dụ. Trả về JSON có khóa sentences là danh sách chuỗi.\n"
                "Ví dụ cùng nhãn:\n" + "\n".join(f"- {x}" for x in examples)
            )
            response = client.post(URL, json={
                "model": MODEL,
                "messages": [
                    {"role": "system", "content": "Bạn tạo dữ liệu phân loại intent. Trả JSON hợp lệ, chỉ gồm sentences. Không thêm giải thích."},
                    {"role": "user", "content": prompt},
                ],
                "format": "json", "stream": False,
                "options": {"temperature": 0.8, "num_ctx": 2048},
            })
            response.raise_for_status()
            content = response.json()["message"]["content"]
            candidates = json.loads(content).get("sentences", [])
            accepted = 0
            for item in candidates:
                if not isinstance(item, str):
                    continue
                text = item.strip().strip('"')
                if not 12 <= len(text) <= 180 or key(text) in known:
                    continue
                known.add(key(text))
                results.append({"input": text, "target": {"intent": label, "route": "REASONING_PATH" if label in REASONING else "FAST_PATH", "slots": {}}, "source": "ollama_qwen2.5_3b_synthetic"})
                accepted += 1
            print(f"{label}: {accepted}", flush=True)
    write_jsonl(DEST, results)
    print(f"Saved {len(results)} synthetic training-only examples to {DEST}", flush=True)


if __name__ == "__main__":
    main()
