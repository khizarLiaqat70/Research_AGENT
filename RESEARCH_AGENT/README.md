# Business Intelligence Research Agent

A multi-agent research pipeline that turns a business/market question into
a structured Business Intelligence report (Executive Summary, Market
Overview, Competitor Analysis, Trends, Opportunities, Risks,
Contradictions, Sources, Confidence Score).

Built to run entirely on **CPU** using **free-tier APIs**:

| Component        | Choice                              | Why                                                          |
|-------------------|--------------------------------------|---------------------------------------------------------------|
| LLM               | **Groq** (`llama-3.3-70b-versatile`) | Free tier, inference runs on Groq's servers, not your CPU     |
| Web search        | **Tavily**                           | Free tier (1000 searches/mo), built for LLM/RAG agents        |
| Embeddings        | `sentence-transformers/all-MiniLM-L6-v2` | ~80MB, embeds instantly on CPU                            |
| Vector store      | **Chroma** (local, file-based)       | No server, no GPU, persists to `./data/vectorstore`           |
| Orchestration     | **LangGraph**                        | Graph-based Plan → Search → Review → Search Again → Write     |
| DB                | SQLite (SQLAlchemy)                  | Zero-config session/report tracking, swap for Postgres later  |
| API               | FastAPI                              | `/research/run` endpoint + session history                    |

## Architecture

```
                 User Query
                     |
              Coordinator (LangGraph)
                     |
   ---------------------------------------------
   |            |              |          |
Planner  <-> Researcher   FactChecker   Critic  -> Writer -> Report
   (loops until "enough_info")
```

- **Planner** — turns the question into targeted search queries covering
  market size, competitors, trends, and risks; also decides after each
  loop whether more research is needed.
- **Researcher** — calls Tavily, falls back to scraping+trafilatura for
  thin results, chunks text, embeds and indexes it into Chroma.
- **Fact Checker** — retrieves relevant chunks and grades extracted
  claims as supported / weak / contradicted / unverified.
- **Critic** — flags missing viewpoints and one-sided sourcing.
- **Writer** — synthesizes everything into the final markdown report and
  extracts a numeric confidence score.

## Project layout (MLOps-style)

```
research-agent/
├── config/            # centralized settings (pydantic-settings, .env driven)
├── src/
│   ├── llm/            # model client — swap providers here only
│   ├── tools/           # search, scraper, embeddings (external I/O, isolated)
│   ├── vectorstore/    # Chroma wrapper
│   ├── db/              # SQLAlchemy models + session factory
│   ├── agents/          # planner, researcher, fact_checker, critic, writer
│   ├── pipeline/        # schemas + LangGraph assembly
│   └── utils/           # logging
├── api/                # FastAPI app + routers
├── scripts/            # CLI runner (no API server needed)
├── tests/               # unit tests, no network/keys required
├── data/                # vectorstore + sqlite db (gitignored)
├── logs/                # rotating log files
├── Dockerfile / docker-compose.yml
├── Makefile
└── requirements.txt
```

## Setup

1. **Get free API keys**
   - Groq: https://console.groq.com/keys
   - Tavily: https://app.tavily.com

2. **Configure**
   ```bash
   cp .env .env
   # paste your GROQ_API_KEY and TAVILY_API_KEY into .env
   ```

3. **Install**
   ```bash
   python -m venv .venv && source .venv/bin/activate
   make install
   ```

4. **Run a query from the CLI**
   ```bash
   make run q="EV charging network market in Southeast Asia"
   ```

5. **Or run the API**
   ```bash
   make api
   # then:
   curl -X POST http://localhost:8000/research/run \
     -H "Content-Type: application/json" \
     -d '{"query": "Competitive landscape for no-code app builders"}'
   ```

6. **Docker**
   ```bash
   make docker-build && make docker-up
   ```

## Tests

```bash
make test
```
Tests cover chunking, scraper heuristics, schema validation, and graph
routing logic — no API keys or network access required.

## Tuning the research loop

In `.env`:
- `MAX_RESEARCH_LOOPS` — how many plan→search→review cycles before writing (default 2)
- `MAX_QUERIES_PER_LOOP` — queries generated per loop (default 4)
- `RESULTS_PER_QUERY` — search results pulled per query (default 5)

Lower these for faster/cheaper runs; raise them for deeper reports.

## Extending

- **Swap LLM provider**: edit `src/llm/client.py` only.
- **Add a new agent** (e.g. a dedicated Regulation Agent): add a file
  under `src/agents/`, wire it into `src/pipeline/graph.py`.
- **Move to Postgres**: change `DATABASE_URL` in `.env` — no code changes.
- **Academic or General variants**: the design intentionally isolates the
  BI-specific prompts in `writer.py`, `fact_checker.py`, and `critic.py`;
  swapping those system prompts (and `schemas.BusinessIntelReport`) is
  enough to retarget the same pipeline at academic or general research.
