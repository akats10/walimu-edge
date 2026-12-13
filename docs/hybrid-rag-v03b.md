# Walimu v0.3b: optional hybrid retrieval

The 22 original syllabus-mapped teaching notes remain the source of truth. This upgrade embeds those notes, not the original copyrighted PDFs. No new curriculum claims or review status changes are introduced.

## Setup (Windows PowerShell)

With Ollama running and the backend stopped, use the existing backend environment:

```powershell
ollama pull nomic-embed-text:v1.5
cd backend
.\.venv\Scripts\python.exe -m app.semantic
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m app.evaluate_retrieval
.\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8000
```

The initial model download needs internet. Indexing and query embedding only use loopback. The index is generated inside `backend/data/private/` and is ignored by Git. Each teammate builds their own. Rebuild when teaching note text, title, keywords or learning goal changes, or when changing the embedding model. A fixed model tag is used, not an immutable weight digest; rebuild after updating that model. Keep the backend stopped during indexing to avoid concurrent model work.

`GET /health` reports index readiness (not proof of a successful query). `POST /retrieval/search` accepts the same input fields as `/ask` and returns sources, actual retrieval method and embedding state, without text generation. Inspect via PowerShell or FastAPI docs while online (Swagger UI assets may use a CDN); the API itself is local. The main UI displays the index availability and actual method on newly generated answers. The normal `ask` and streaming endpoints continue to work without an index. In case of a query error the app uses BM25 rather than any cloud fallback.

## Algorithm

- Metadata filter by subject and level, then existing BM25 and local cosine similarity.
- Documents and queries use Nomic retrieval prefixes. Vectors are normalized and cached on disk; corpus fingerprint guards against stale notes.
- Weighted reciprocal rank fusion favors lexical matches, while semantic-only retrieval requires a heuristic similarity >= 0.65 and a top-1/top-2 margin >= 0.025. These values are not calibrated; assess false matches and missed matches before release.
- At most two passages for the tutor prompt. No extra external database or package. The embedding request asks Ollama to unload the model immediately (`keep_alive: 0`); this can reduce residency at the cost of reload latency. It does not guarantee RAM usage.
- Both AI endpoints and diagnostic search use the existing inference lock. Streaming retrieval runs in a worker thread to avoid blocking the event loop; stopping a request may not interrupt an in-flight embedding call immediately. Keep the single-user local deployment assumption.

## Validation

Automated tests use isolated temporary indices and mocked embeddings; no network or installed model is needed. `app.evaluate_retrieval` is a real local smoke benchmark comparing expected top-1 or abstention across 12 authored queries. It prints measured results; no assumption that hybrid outperforms BM25. Use independent teacher-reviewed queries for real accuracy evaluation. Actual Qwen inference, embedding model quality, frontend build, latency and memory are to be tested on target hardware. A retrieved source is not evidence that the generated answer is correct.
