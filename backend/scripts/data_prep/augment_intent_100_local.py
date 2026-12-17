"""Generate training-only paraphrases for the 41 additional intents."""
from __future__ import annotations

import json
import re

import httpx

from scripts.data_prep.build_intent_100 import OUTPUT, SEEDS
from scripts.data_prep.build_intent_expansion import key, read_jsonl, write_jsonl

URL = "http://127.0.0.1:11435/api/chat"
DEST = OUTPUT / "llm_augmented_41_train.jsonl"
FOREIGN_WORDS = re.compile(
    r"\b(?:ingin|kurangi|hapus|tugas|saya|kamu|jadwal|dengan|untuk|ganti|ini|uang|belanja|tidy|setelah|buat|tolong|berapa|simpan|acara|membatalkan)\b",
    flags=re.IGNORECASE,
)


def main() -> None:
    known = {key(row["input"]) for part in ("train", "val", "test") for row in read_jsonl(OUTPUT / f"kev_{part}.jsonl")}
    known.update(key(row["input"]) for row in read_jsonl(OUTPUT.parent / "expanded" / "llm_augmented_train.jsonl"))
    results = []
    with httpx.Client(timeout=180) as client:
        for label, block in SEEDS.items():
            examples = block.split("|")[:6]
            prompt = (
                f"Tạo 35 câu yêu cầu tiếng Việt tự nhiên cho intent {label}. "
                "Mỗi câu phải cùng hành động với ví dụ, không biến câu hỏi thành lệnh ghi, "
                "không đổi đối tượng (giao dịch, ngân sách, quỹ, task, sự kiện, nhắc nhở). "
                "Dùng từ vựng và tình huống đa dạng, câu ngắn/dài, một số câu không dấu. "
                "Không chép ví dụ. Trả JSON chỉ có khóa sentences là mảng chuỗi.\n"
                "Ví dụ cùng intent:\n" + "\n".join(f"- {x}" for x in examples)
            )
            response = client.post(URL, json={"model": "qwen2.5:3b", "messages": [
                {"role": "system", "content": "Bạn tạo dữ liệu phân loại intent. Chỉ trả JSON hợp lệ, không giải thích."},
                {"role": "user", "content": prompt},
            ], "format": "json", "stream": False, "options": {"temperature": 0.85, "num_ctx": 2048}})
            response.raise_for_status()
            content = json.loads(response.json()["message"]["content"])
            count = 0
            for sentence in content.get("sentences", []):
                if not isinstance(sentence, str):
                    continue
                sentence = sentence.strip().strip('"')
                if not 12 <= len(sentence) <= 180 or key(sentence) in known or FOREIGN_WORDS.search(sentence):
                    continue
                known.add(key(sentence))
                results.append({"input": sentence, "target": {"intent": label, "route": "FAST_PATH", "slots": {}}, "source": "ollama_qwen2.5_3b_synthetic"})
                count += 1
            print(f"{label}: {count}", flush=True)
    write_jsonl(DEST, results)
    print(f"Saved {len(results)} training-only paraphrases to {DEST}", flush=True)


if __name__ == "__main__":
    main()
