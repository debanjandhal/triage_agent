# Triage Agent — autonomous support agent with human-in-the-loop

An AI support agent for a fictional SaaS ("Flowspace") that reads a customer ticket,
**retrieves** relevant knowledge-base articles, **decides** whether it can answer, and
either **acts** (drafts a reply / calls a tool like issuing a refund) or **escalates** to
a human reviewer. A **confidence gate** and an **approval queue** keep risky actions under
human control.

The point of the project is not "the model answered" — it's the production-shaped scaffolding
around the model: retrieval quality, tool-calling, confidence gating, escalation logic, and
a human approval loop, all measured with hard numbers.

## Architecture

```
                ┌─────────────┐
   ticket ─────▶│  retrieve   │  semantic search over KB (Qdrant + FastEmbed)
                └──────┬──────┘
                       ▼
                ┌─────────────┐
                │   reason    │  Claude reads ticket + context, proposes an action
                │  (draft +   │  and a self-assessed confidence, and may request a tool
                │  confidence)│
                └──────┬──────┘
                       ▼
                ┌─────────────┐   confidence ≥ threshold & low-risk
                │    gate      │──────────────────────────────┐
                └──────┬──────┘                               ▼
          low conf /   │                              ┌───────────────┐
          risky action │                              │  act / reply   │  auto-resolve
                       ▼                              └───────────────┘
                ┌─────────────┐   LangGraph interrupt
                │  escalate    │──────────────▶  human reviewer (Streamlit)
                │  (HITL)      │◀──────────────  approve / edit / reject
                └─────────────┘
```

- **Retrieval / RAG** — markdown KB → chunked by section → embedded locally with FastEmbed
  (`BAAI/bge-small-en-v1.5`) → stored in **Qdrant**. No API key needed for retrieval.
- **Reasoning** — Claude (`claude-opus-4-8` by default) via the Anthropic SDK, grounded on the
  retrieved context, returning a structured decision (answer, confidence, optional tool call).
- **Tools** — mock account actions (`lookup_subscription`, `issue_refund`,
  `send_password_reset`) so tool-calling and gating are real without touching a real backend.
- **Confidence gate + escalation** — answers below `CONFIDENCE_THRESHOLD`, or actions flagged
  risky, route to a human instead of auto-executing.
- **Human-in-the-loop** — a **LangGraph** interrupt pauses the run; a **Streamlit** reviewer
  inbox approves, edits, or rejects the proposed action; the graph resumes from the checkpoint.
- **Eval** — RAGAS for retrieval quality, plus two agent metrics: **auto-resolution rate** and
  **escalation precision**.

## Quickstart

```bash
# 1. Install (uses uv; Python 3.12 is pinned via .python-version)
uv sync

# 2. Build the vector index from the knowledge base (no API key needed)
uv run python -m triage_agent.knowledge.ingest

# 3. Try retrieval on its own
uv run python -m triage_agent.cli search "how do I get a refund?"

# 4. Add a Claude key for the reasoning parts, then run a ticket through the agent
cp .env.example .env       # then set ANTHROPIC_API_KEY (or run `ant auth login`)
uv run triage run FS-1003  # or: uv run triage run-all

# 5. Review escalations in the dashboard
uv run streamlit run app/dashboard.py
```

> **Qdrant note:** with `QDRANT_URL` unset, Qdrant runs embedded (a folder on disk) and locks
> that folder to one process. To run the dashboard and the agent at the same time, start the
> server instead: `docker compose up -d` and set `QDRANT_URL=http://localhost:6333`.

## Project layout

```
data/knowledge_base/       # markdown KB articles (the RAG corpus)
data/tickets/              # sample tickets (jsonl), labeled for eval
src/triage_agent/
  config.py                # env-driven settings
  knowledge/               # ingest.py, retriever.py, store.py (Qdrant + FastEmbed)
  tools/actions.py         # mock account actions the agent can call
  agent/                   # state.py, nodes.py, graph.py (LangGraph + HITL interrupt)
  cli.py                   # run tickets / search from the terminal
app/dashboard.py           # Streamlit reviewer inbox (approve / edit / reject)
eval/                      # ragas_eval.py, metrics.py
```

## Status / roadmap

- [x] Project scaffold, config, knowledge base + sample tickets
- [x] Retrieval layer (Qdrant + FastEmbed), verified end-to-end
- [x] Mock tools + agent state
- [x] LangGraph graph: retrieve → reason → gate → act/escalate, with HITL interrupt
- [x] Streamlit reviewer inbox
- [x] RAGAS retrieval eval + auto-resolution / escalation-precision metrics (scaffold)

Everything except the LLM reasoning runs without a key. Add `ANTHROPIC_API_KEY`
(or `ant auth login`) to run the agent, the dashboard end-to-end, and the evals.
Next: tune the confidence threshold and gate rules against `eval/metrics.py`, and
expand the KB + ticket set.

## Metrics story (what recruiters see)

- **Retrieval quality** — RAGAS context precision/recall on a labeled question set.
- **Auto-resolution rate** — % of tickets resolved without a human.
- **Escalation precision** — of the tickets it escalated, how many *should* have been escalated
  (measured against the labels in `sample_tickets.jsonl`). The pair shows the agent is
  calibrated: high auto-resolution without dumping risky cases on humans, and escalations that
  are actually warranted.
