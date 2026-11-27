"""Manual prototype for the local Russian sentiment model.

Run from backend/:
    python experiments/prototype_nlp.py
"""

import json
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("HF_HOME", str(Path(__file__).resolve().parents[1] / ".hf_cache"))
os.environ.setdefault("HF_HUB_OFFLINE", "1")

from huggingface_hub import snapshot_download
from transformers import pipeline


MODEL_ID = "seara/rubert-tiny2-russian-sentiment"
SAMPLES = [
    "Отличное обслуживание, всё понравилось",
    "Очень плохое качество, больше не приду",
    "Обычное кафе, ничего особенного",
    "Тамак абдан жакшы болду",
    "Кызмат көрсөтүү начар болду",
]


def main() -> None:
    started = time.perf_counter()
    model_path = snapshot_download(MODEL_ID, local_files_only=True)
    classifier = pipeline("text-classification", model=model_path, tokenizer=model_path, device=-1)
    load_seconds = round(time.perf_counter() - started, 2)

    started = time.perf_counter()
    predictions = classifier(SAMPLES, truncation=True, max_length=256)
    inference_seconds = round(time.perf_counter() - started, 2)

    output = json.dumps({
        "model": MODEL_ID,
        "device": "cpu",
        "load_seconds": load_seconds,
        "inference_seconds_for_five_texts": inference_seconds,
        "predictions": [
            {"text": text, "label": item["label"], "confidence": round(float(item["score"]), 4)}
            for text, item in zip(SAMPLES, predictions)
        ],
    }, ensure_ascii=False, indent=2)
    sys.stdout.buffer.write(output.encode("utf-8"))


if __name__ == "__main__":
    main()
