# RAG Layer For JD Analysis And Mock Interview

This layer is optional and does not change the existing matching score.

## Purpose

- Embed the existing JD dataset.
- Retrieve related JD context for candidate questions.
- Improve Mock Interview and JD explanation with real JD context.
- Fall back safely if Ollama or the RAG index is unavailable.

## Build The Index

```powershell
python scripts\build_rag_index.py
```

Default output:

```text
data/rag/job_index.json
```

The script reads `data/processed/jobs_clean.json` first. If that file is
missing, it falls back to the configured Excel job sources.

## Recommended Ollama Embedding Model

```powershell
ollama pull nomic-embed-text
$env:OLLAMA_EMBED_MODEL="nomic-embed-text"
python scripts\build_rag_index.py
```

If Ollama is unavailable, the script uses a local hashing fallback so the app
does not crash. The fallback is useful for development, but semantic retrieval
quality is better with `nomic-embed-text`.

## Runtime Behavior

- `/api/explain/job/<job_id>` uses selected JD + CV + score breakdown + retrieved JD context.
- `/interview/chat` uses CV + candidate question + retrieved JD context for advisory questions.
- Existing score/ranking remains unchanged.
- If RAG fails, the old deterministic fallback response is still returned.
