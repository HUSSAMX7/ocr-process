# ocr-process

Arabic invoice upload and retrieval.

## Run

```bash
uv sync
uv run uvicorn ocr_process.app:app --reload
```

Open http://127.0.0.1:8000

Stored files and SQLite metadata are written under `data/` by default. Set `OCR_PROCESS_DATA_DIR` to use another directory.

## Test

```bash
uv run pytest
```
