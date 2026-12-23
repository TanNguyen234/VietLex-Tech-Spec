# AGENTS.md — VietLex Engineering Rules

Mandatory repository contract for every AI coding agent (Antigravity, Claude, Gemini, etc.). This repository is no longer managed by Codex; vendor-specific Codex configs and model-switching directives are retired. Current source code and tests override historical plans.

## Source Precedence & Context Pointers

Resolve repository truth in this exact order before making design or runtime assumptions:

`current code/tests` → [`app/config.py`](app/config.py) → [`docs/DOCUMENTATION_INDEX.md`](docs/DOCUMENTATION_INDEX.md) → [`docs/PROJECT_CONTEXT.md`](docs/PROJECT_CONTEXT.md) → [`docs/CURRENT_ARCHITECTURE.md`](docs/CURRENT_ARCHITECTURE.md) → current runbooks → historical plans.

Load out-of-context references only when the task enters that branch:
- **Always read before touching runtime, API, or eval logic:** `AGENTS.md`, [`docs/PROJECT_CONTEXT.md`](docs/PROJECT_CONTEXT.md), [`docs/AGENT_WORKFLOW.md`](docs/AGENT_WORKFLOW.md), [`docs/CURRENT_ARCHITECTURE.md`](docs/CURRENT_ARCHITECTURE.md), [`app/config.py`](app/config.py), and affected source/tests.
- **Documentation / architecture / status work:** read [`docs/DOCUMENTATION_INDEX.md`](docs/DOCUMENTATION_INDEX.md) first so historical plans are not treated as active specs.
- **Benchmarking or retrieval changes:** read [`docs/evaluation/`](docs/evaluation/) manifests and verify current code/config; do not revive superseded Qdrant-durable, Cohere, Gemini-embedding-only, or mandatory-Ragas designs.

## Engineering Governance & Priority

VietLex is a Vietnamese legal RAG system over a pinned corpus of 518,255 documents. Prioritize measurable, reproducible, technically honest retrieval and verification over unmeasured feature growth. Treat the latest unverified runtime state conservatively: never call the system production-ready without a reproducible benchmark.

Every agent follows one consistent four-phase discipline across all tasks:
1. **Plan & Impact Analysis:** Classify work as `runtime`, `evaluation`, `ingestion`, or `documentation`. Freeze scope, failure mode, focused test target, and authorization boundaries before editing.
2. **Focused TDD Implementation:** Write or update a focused test first, observe the intended `RED` failure, then apply one minimal root-cause fix (`karpathy-guidelines` / `test-driven-development`).
3. **Two-Axis Review:** Audit the stable diff along **Standards** (security, error observability, code hygiene) and **Spec Fidelity** before running broad suites.
4. **Evidence-Backed Verification:** State exact commands, exit codes, unit vs live-provider distinctions, remaining `NOT RUN` scope, Git state, and remote effects.

## Pinned Architecture

- **Local pinned corpus:** 518,255 documents in SQLite/Zstandard (`content_store.sqlite3`) + `LegalFtsIndex` supporting title search, exact/short document-number lookup (`_normative_search_sort_key` national-over-local hierarchy), and bounded sector filtering — not verified article/body search.
- **Online V4 curated subset:** `6,541` curated documents reconciled across Qdrant `vietlex-legal-rag-v3-vertex-1024` (1024d `gemini-embedding-2` dense + sparse IDF, Golden-50-gated equal RRF+DBSF rank blend), Qdrant `vietlex-legal-body-search-v1`, and Supabase `public.legal_documents`. Explicitly NOT full 518,255-document online coverage.
- **Runtime pipeline switch:** `USE_LEGACY_FREE_PIPELINE=false` selects Vertex/Qdrant v3 (default); `true` selects Pinecone `vietlex-legal-rag-v1` (namespace `legal-documents-v1`, 384d `intfloat/multilingual-e5-small` + local `FastSparseEncoder` max 64 terms, Qdrant `answerdotai/answerai-colbert-small-v1` / Pinecone `bge-reranker-v2-m3` reranker) and MUST block every Google Cloud/Vertex call before client creation. Never silently cross-fallback between v3 and legacy retrieval contracts.
- **Chunking & evidence budgets:** Original query feeds sparse/exact retrieval; rewritten query may feed dense retrieval (`Pinecone` + local `FTS` run concurrently). Resolved statutes are structurally chunked at 220 approximate whitespace tokens (overlap 24); final chat evidence caps at 3 chunks / 720 context tokens. Workspace full-document review budgets use `RESEARCH_CONTEXT_MAX_WORDS`.
- **Reranker & provider changes:** V3 uses the Golden-50-gated RRF+DBSF blend; ColBERT remains rejected on v3 due to worse A/B results. Any provider or ranking change requires an A/B benchmark on identical inputs.

## Mandatory Guardrails, Security & Privacy

- **Enforced guardrails & Zero-Leak streaming:** Public `/chat` and `/chat/stream` always run guardrails in `enforce` mode; client/config switches cannot disable them. `/chat/stream` uses server-side buffering (Option A Zero-Leak): keep `delta` tokens server-side until `verify_clause_citations`, `check_output_guardrails`, and `strip_context_echo(redact_pii(...))` succeed. Static deterministic guidance skips the output guardrail only after the input guardrail passes. Technical guardrail failures remain typed failures, never hallucination blocks.
- **Evaluation privacy:** Public `/evaluation-lab` renders static benchmark tables only (`admin_view=False`) and never queries or exposes `evaluation_logs`. Live user interaction logs remain strictly behind `require_admin` on `/admin/evaluations`.
- **Web & API boundaries:** Preserve CSRF verification, CORS, `Cache-Control: no-store` on dynamic responses, strict CSP (`script-src 'self'`; `style-src 'self'`; zero inline `style=` or `on*=`), owner-scoping (`_owned_workspace` / `client_id`), `require_admin`, separated `CHAT_RATE_LIMIT` vs `WORKSPACE_ANALYSIS_RATE_LIMIT`, and `ReviewerDemoMiddleware` AI quotas (including `/research/synthesize`).
- **Secrets & observable errors:** Load secrets exclusively through [`app/config.py`](app/config.py). Keep keys and raw private content out of logs, errors, prompts, and tests (log hashes or `trace_id` instead). Provider and database errors must stay typed and logged (`error_type`); replace silent `except Exception: pass` blocks with explicit structured warnings or HTTP error mapping.

## Change Workflow & Standard Commands

1. Execute project Python checks with the repo virtual environment (no `PYTHONPATH` overrides in healthy `.venv`):
   - **Lint:** `.\.venv\Scripts\ruff.exe check app tests scripts`
   - **Static gate:** `.\scripts\verify.ps1 static`
   - **Frontend DOM/JS suite:** `node --test tests/*.test.cjs`
   - **Offline pytest suite:** `.\.venv\Scripts\python.exe -B -m pytest tests -q -m "not live"` (or focused `.\scripts\verify.ps1 focused <test_path>`)
2. Follow `RED -> fix -> focused GREEN -> stable diff review -> broad/full suite once -> report`. Any later edit to `app/` or `tests/` invalidates prior verification proof and requires re-running affected gates.
3. Generate immutable benchmark artifacts only after source and configuration are stable; include `git_dirty=true` and diff SHA-256 in dirty-tree manifests.
4. Keep `git worktrees` OFF by default unless a task explicitly asks for isolation.

## Evaluation Contract

- Deterministic code-based evaluation is the default; Ragas / LLM judges are opt-in and must make zero network/LLM calls during default tests and evaluation runs.
- Decouple online retrieval/generation/guardrails from offline deterministic metrics and optional judge scoring; release online semaphores before offline scoring, reporting, or checkpoint writes.
- Retrieval metrics cover document/article/clause `Recall@K`, `MRR`, `nDCG@K`, exact-reference hit, multi-hop full/partial coverage, stage survival, `no_candidate` rate, and technical-error rates. Answer metrics cover normalized exact match, token P/R/F1, character F1, ROUGE-L/CHRF, expected number/date/entity P/R, citation P/R/coverage, invalid citations, refusal P/R, and mixed claim-plus-refusal rate — each reporting numerator, denominator, coverage, skipped cases, and skip reasons.
- Store each run in an immutable `docs/evaluation/runs/<run-id>/` directory containing manifest (run ID/time, Git SHA/dirty proof, dataset revision/SHA-256, config fingerprint, exact command, provider/model IDs, metric version), configuration, raw results, and report.

## Authority Boundaries & Git Hygiene

Request explicit authorization before executing destructive or external-impact actions:
- Delete/recreate Pinecone indexes or Qdrant collections, or run full-corpus ingestion / rebuild persistent vectors (`--delete-existing`, `--yes`, collection drops).
- Delete local SQLite content stores, checkpoints, or FTS indexes.
- Overwrite user-owned evaluation reports/checkpoints, modify `.env`, change production credentials, or invoke paid/live providers during provider-free tasks.
- Commit, push, merge, open PRs, or promote human-only legal-effect evidence.

Changing E5 prefixes, embedding models/dimensions, Pinecone metrics, sparse document representation, persistent filter metadata, or one-vector-per-document topology requires a migration plan and explicit reingestion approval; keep query and ingestion contracts symmetric.

When committing changes, stage explicit file paths (`git add <file>...`) and inspect `git diff --cached --name-status`. Keep untracked `artifacts/`, `benchmark_fixtures/`, `data/`, and scratch outputs out of Git commits unless explicitly intended.

## Repository Exploration

When Code Review Graph (CRG) MCP tools are available and cover the current tree, call `get_minimal_context_tool` first and validate graph findings against source (`git status --short` reveals untracked/newer files CRG may miss). Otherwise, explore via targeted `rg` / `Select-String` queries and bounded `read_file` slices (`<= 150` lines).

## Agent skills

### Issue tracker

Issues are tracked in GitHub Issues (`TanNguyen234/VietLex-Tech-Spec`) via the `gh` CLI. See `docs/agents/issue-tracker.md`.

### Triage labels

Default five-role triage label vocabulary (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`). See `docs/agents/triage-labels.md`.

### Domain docs

Single-context layout (`GLOSSARY.md` + `docs/adr/` created lazily). See `docs/agents/domain.md`.
