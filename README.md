# AI Engineer Copilot 🚀

One full AI project combining the Developer → AI Engineer roadmap (Part 7/7 — Build, Deploy & Showcase):

1. **Chat with PDFs (RAG app)** — ingest PDF/text, chunk, BM25 retrieval, answers **only from your docs** with page citations, refusal when unsupported.
2. **AI Agent with Tools (MCP-style)** — tool registry with permission scopes, risk levels and human-approval gate: `calculator` (safe AST, no eval), `doc_search`, `summarize`, simulated `send_email`.
3. **Chatbot API with FastAPI** — validated endpoints, automatic OpenAPI docs, rate/size limits, security headers.
4. **Deploy & Share** — Dockerfile + docker-compose, simple animated UI, this README.
5. **Showcase** — GitHub-ready, tested, measured results below.

No paid API or LLM key is required: answers are extractive and grounded, so every claim traces to a cited chunk. An optional `OPENAI_API_KEY` env var is documented in `.env.example` for a future generative layer.

## Architecture
```
Upload PDF/text ─► extract (pypdf) ─► chunk (600 chars, overlap) ─► BM25 index
Question ─► /chat ─► retrieve top-k ─► overlap gate ─► extractive answer + citations
                                          └─ weak evidence ─► refusal
Agent ─► /agent/run ─► scope check ─► risk/approval gate ─► tool (calculator/doc_search/summarize)
```

## Run locally
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
# UI http://localhost:8000/   API docs http://localhost:8000/docs
```

## Run with Docker
```bash
docker compose up --build
# http://localhost:8000/
```

## API examples
```bash
curl localhost:8000/health
curl -F file=@your.pdf localhost:8000/ingest
curl -X POST localhost:8000/chat -H 'Content-Type: application/json' \
  -d '{"question":"What does hybrid search combine?"}'
curl -X POST localhost:8000/agent/run -H 'Content-Type: application/json' \
  -d '{"tool":"calculator","arguments":{"expression":"12*(3+4)"},"scopes":["compute"]}'
```
Endpoints: `GET /health`, `GET /tools`, `POST /ingest`, `POST /chat`, `POST /agent/run`, `GET /docs`.

## Measured results (run 2026-12-21)
- **10/10 unit/API tests pass** (`python -m unittest discover -s tests`): health, grounded chat + citations, refusal, text ingest → chat, file-type rejection, blank-PDF graceful 422, safe calculator (code injection rejected), scope + approval gates, doc_search tool, request validation.
- **Grounded-answer eval 6/6** (`python eval.py`): 3 answerable questions answered with citations, 3 unanswerable refused.
- 50 `/chat` calls in 0.099s locally (TestClient).
- UI JavaScript syntax verified; standalone demo mode works without the API.

## Security / guardrails
`.env` gitignored, placeholders only in `.env.example`; upload size limit (5 MB default), rate limit (60/min), file-type allowlist, Pydantic validation, no `eval`, tool scopes default-deny, high-risk tool needs explicit approval, security headers.

## Limitations
- Extractive answers, not generative LLM prose (by design — grounded, free, no key).
- BM25 keyword retrieval, not embeddings; scanned PDFs need OCR (returns clear 422).
- In-memory index; restart clears ingested docs (demo doc reseeds). Production: persist index/vector DB, auth, HTTPS.
