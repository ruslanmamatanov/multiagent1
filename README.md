# Multi-Agent AI Analyst

A supervisor-led multi-agent system: a **supervisor** routes questions to specialist
agents (**retriever**, **web**, **data/SQL**, **code**), a **critic** verifies the
answer before it ships, plus **long-term memory**, an **evaluation harness**
(RAGAS + LLM-judge), **Langfuse tracing**, and a **streaming frontend** — deployable
for $0, no credit card.

Built to the "Multi-Agent AI Analyst — Project Guide & Rubric" (F1–F14).

## Repo layout

```
backend/
  app/
    config.py         F1  shared config, LLM/embeddings clients
    state.py           F1  AgentState (shared graph state)
    ingestion.py        F2  chunk + embed + Qdrant
    agents/
      retriever.py       F3
      web.py             F4
      data_sql.py        F5  text-to-SQL, read-only guard
      code_agent.py       F6  sandboxed Python (subprocess + timeout)
      supervisor.py         F7  router
      critic.py              F8  verifier + answer generation
    graph.py                    F9  LangGraph wiring
    memory.py                       F10 long-term memory
    eval/
      testset.json                  F11 12-question test set
      harness.py                    F11 RAGAS + LLM-judge runner
    observability.py                    F12 Langfuse callbacks
    main.py                                  FastAPI server (blocking + SSE stream)
  data/
    make_db.py           generates the synthetic company.db (SQLite)
    docs/                sample markdown docs for the retriever
frontend/                F13 Next.js streaming trace UI
deploy/
  render.yaml             F14 backend deploy (Render, free)
  colab_gradio_app.py      F14 easiest alternative (Colab + Gradio share link)
docs/
  ERROR_ANALYSIS_TEMPLATE.md   fill in after running the eval harness
```

## 1. Setup (local)

```bash
cd backend
python -m venv .venv && source .venv/bin/activate     # optional but recommended
pip install -r requirements.txt

cp .env.example .env
# edit .env — at minimum set GOOGLE_API_KEY
# get a free key (no card): https://aistudio.google.com/apikey

python data/make_db.py        # generates data/company.db (already done once)
python -m app.ingestion        # F2 — embeds the sample docs into Qdrant (local, on-disk)
```

Optional keys (project works fully without them, features degrade gracefully):
- `TAVILY_API_KEY` — https://tavily.com (F4 web agent; skips cleanly if unset)
- `LANGFUSE_PUBLIC_KEY` / `LANGFUSE_SECRET_KEY` — https://cloud.langfuse.com (F12 tracing)

## 2. Try it

```bash
# one question, end-to-end, from the terminal
python -m app.graph "How many customers have churned in APAC, and why?"

# or run the API
uvicorn app.main:app --reload
# then POST http://localhost:8000/ask  {"question": "..."}
# or GET  http://localhost:8000/ask/stream?question=... for the live SSE trace
```

Try a few different question types to see routing (F7) work:
- *"How many customers are in APAC?"* → routes to **data** (SQL)
- *"Why is churn high in Latin America?"* → routes to **retriever**
- *"What's the average price across all three plans?"* → routes to **code**
- *"And the previous quarter?"* (as a follow-up) → pulls in **memory** (F10)

## 3. Evaluate (F11)

```bash
python -m app.eval.harness              # with critic (default)
python -m app.eval.harness --no-critic  # ablation, for the "with vs without critic" table
```

Prints an LLM-judge average (1–5) and RAGAS faithfulness / answer-relevancy /
context-precision. Run both and paste the two tables into your submission.

## 4. Frontend (F13)

```bash
cd frontend
cp .env.example .env.local     # point NEXT_PUBLIC_BACKEND_URL at your backend
npm install
npm run dev
```

Open http://localhost:3000 — asks stream the live agent trace (supervisor →
data → code → critic → answer) via Server-Sent Events.

## 5. Deploy (F14) — pick one

**Easiest, no server, no card:** open Colab, install deps, run
`deploy/colab_gradio_app.py` → `demo.launch(share=True)` gives a public link
for ~72h.

**Always-on:** push this repo to GitHub, then:
- Backend → Render, "New Blueprint", point at `deploy/render.yaml`, set
  `GOOGLE_API_KEY` (and optional keys) in the dashboard.
- Frontend → Vercel, import the `frontend/` folder, set
  `NEXT_PUBLIC_BACKEND_URL` to your Render URL.

Both are free tiers, no credit card.

## Submission checklist (from the guide)

- [x] Uses your own free API keys (not shared) — set in `backend/.env`, never committed
- [x] Repo with supervisor graph + 4 specialist agents + critic (`app/graph.py`, `app/agents/`)
- [x] Real database wired for text-to-SQL, read-only (`app/agents/data_sql.py` — tested, see below)
- [x] Code agent sandboxed with a runtime cap (`app/agents/code_agent.py` — subprocess + 8s timeout)
- [x] Long-term memory recalls an earlier turn (`app/memory.py`)
- [ ] Evaluation: RAGAS + LLM-judge on a test set, results reported — **run `app/eval/harness.py` and paste output**
- [ ] Langfuse tracing enabled (trace screenshot) — **set your Langfuse keys and take the screenshot**
- [ ] Backend + frontend deployed (public URLs) — **needs your Render/Vercel/Colab account**
- [ ] README with graph diagram, metrics table, error analysis — **fill `docs/ERROR_ANALYSIS_TEMPLATE.md`**

Everything checked is built and verified working in this repo. The unchecked
items need your live API keys and your own hosting accounts to actually run/deploy —
I can't create those on your behalf, but every config file is ready to go.

## What's already verified (no API key needed)

- Graph compiles with all 9 nodes wired exactly per Visual 1 in the guide
- SQL read-only guard rejects `DROP`/`DELETE`/`UPDATE`/stacked statements, accepts `SELECT`
- Code agent runs in an isolated subprocess and is correctly killed after an 8s timeout
- FastAPI server boots and `/health` reports which keys are configured
- Synthetic DB generates 200 customers / ~2,100 invoices across 4 regions with realistic churn skew
