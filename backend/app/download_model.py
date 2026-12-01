"""Explicit command for downloading the Russian sentiment model."""

import sys

from .analysis import CACHE_DIR, MODEL_ID


def download_model() -> str:
    from huggingface_hub import snapshot_download

    return snapshot_download(MODEL_ID, cache_dir=CACHE_DIR, local_files_only=False)


def main() -> int:
    try:
        model_path = download_model()
    except Exception as error:
        print(f"Не удалось скачать NLP-модель: {error.__class__.__name__}", file=sys.stderr)
        return 1

    print(f"Модель {MODEL_ID} сохранена в локальный кэш: {model_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
