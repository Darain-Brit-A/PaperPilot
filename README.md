# PaperPilot

An exam copilot built on a course's past question papers and notes.

- Upload papers and notes as PDF, including image-only scans (OCR).
- See which topics come up in the most papers and carry the most marks.
- Ask questions of your notes and get answers with page citations. Every quote is checked in code.
- Build a mock paper in the paper's format from real past questions.
- Get a revision plan working back from the exam date.
- Read answers in English or Tamil (Tamil needs a Groq key).
- Share a subject's question bank with classmates through a revocable read-only link.

All sample material in `samples/` is synthetic.

## Architecture

```mermaid
flowchart LR
  B[Next.js + Tailwind] -->|HTTP JSON| A[FastAPI, no torch]
  A --> DB[(Postgres + pgvector)]
  W[Worker: Docling + OCR] --> DB
  A -->|strict JSON schema, cached| G[Groq LLM]
  A --- E[bge-small embeddings]
  W --- E
```

A PDF is stored in Postgres with status `queued`. The worker claims it with `FOR UPDATE SKIP LOCKED`, reads it with
Docling line by line, then either chunks it (notes, never across a page) or splits it into questions (papers).

How an answer is built: vector search and full-text search over the subject's notes are merged with reciprocal rank
fusion; the model returns claims, each with a chunk id and a quote; a claim survives only if that chunk was retrieved and
the quote occurs in it, and a second, smaller model then agrees that the quote states the claim. No surviving claim means "Not in your notes". Page numbers come from the database, never from
the model. The code check proves the quote exists. The second check is a model's judgement, so it can still be wrong.

## Run it (Windows, PowerShell)

Needs Docker Desktop, [uv](https://docs.astral.sh/uv/) and Node 20.9 or newer. The first run downloads PyTorch and the
OCR, layout and embedding models.

```powershell
# 1. database (port 54329, this machine only)
docker compose up -d

# 2. API, terminal 1
cd backend
uv sync --python 3.12
uv run uvicorn --factory paperpilot.api:create_app --host 127.0.0.1 --port 8000

# 3. worker, terminal 2 (reads the PDFs)
cd backend
uv run python -m paperpilot.worker

# 4. web, terminal 3
cd web
npm install
npm run dev
```

Open http://localhost:3000, add a subject, upload the four files in `samples/`, then press "Group questions into
topics" in the Topics tab.

Use `127.0.0.1`, not `localhost`, in database URLs: on the development machine `localhost` added about 20 seconds to
every new connection.

## Keys and where they go

None are needed locally. Without a Groq key the app runs in **demo mode**: answers are sentences picked from your notes
by word overlap, topic names are keywords, and Tamil is not available.

| Value | File | Secret? |
|---|---|---|
| `GROQ_API_KEY` | `backend/.env` | Yes |
| `DATABASE_URL` (Supabase connection string) | `backend/.env` | Yes |
| `SUPABASE_URL`, `APP_ENV=production`, `WEB_ORIGIN`, `ALLOWED_HOSTS` | `backend/.env` or host settings | No |
| `NEXT_PUBLIC_API_URL`, `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY` | `web/.env.local` | No, public |

Never put the Supabase service-role key or the Groq key in `web/`.

## Security notes

- Without `SUPABASE_URL` there is one fixed local user and no password. Keep the API on `127.0.0.1`. With
  `APP_ENV=production` and no `SUPABASE_URL`, the API refuses requests.
- With Supabase, tokens are kept in httpOnly cookies by the web app's server, which forwards API calls. PDFs go
  straight to the API with a one-use upload ticket. Each request needs a JWT, verified against the project's JWKS. Every query filters by owner. Row level
  security is on with no policies, so Supabase's public REST API exposes nothing.
- Uploads must start with the PDF signature and be 20 MB or less; the worker reads at most 200 pages. PDFs from
  strangers are still untrusted input to a PDF parser.
- Share links hold a random token; only its hash is stored. The token is part of the URL, so server logs record it.
  Revoke a link if it leaks.
- Asking and topic grouping are limited to 10 requests a minute per user, counted in one API process, and to 50 a day
  (`LLM_DAILY_LIMIT`). Each user can store 200 MB (`STORAGE_LIMIT_MB`). Upload tickets also live in one process.
- `pillow` 13.0.0 has an open advisory (CVE-2026-137940) in `ImageMath`, which nothing here calls. Upgrade when a fix ships.

## Deploy (not done, not tested on a host)

- Database and sign-in: a Supabase project. Use its connection string as `DATABASE_URL`; the API creates the tables.
- API: `backend/Dockerfile` (no Docling in the image). bge-small needs a few hundred MB of memory.
- Web: any Next.js host, with `web/` as the root directory.
- Worker: run it on your own computer with the production `DATABASE_URL`.

Free tiers change; check current limits. Groq's free plan is roughly 100 requests a day, so replies are cached.

## Tests and scores

```powershell
cd backend
uv run pytest                  # includes real Docling OCR runs (slow)
uv run pytest -m "not slow"
uv run python evals/run.py
```

`evals/run.py` on the synthetic notes (15 paraphrased questions, 5 pages, **5 chunks**), measured 27 December 2026:

| Retrieval | hit@1 | hit@3 | MRR |
|---|---|---|---|
| Vector only (bge-small) | 14/15 | 15/15 | 0.97 |
| Full text only | 12/15 | 15/15 | 0.89 |
| Hybrid (used by the app) | 13/15 | 15/15 | 0.93 |

The corpus is far too small to rank these methods: hybrid did **not** beat vector search here, and hit@3 out of 5 chunks
says little. In demo mode the word-matching stand-in answered only 4 of 15 in-notes questions and refused 5 of 5
off-topic ones. That measures the stand-in, not a language model.

## 60-second video script

| Time | Screen | Say |
|---|---|---|
| 0-8 s | Home page, type "Operating Systems" | "Before every exam I dig through old question papers. PaperPilot does that for me." |
| 8-18 s | Upload three papers, one a scan, and the notes | "It reads typed and scanned PDFs." |
| 18-28 s | Topics tab, press Group | "These topics come up in every paper, and this is their share of the marks." |
| 28-40 s | Ask "What are the conditions for deadlock?" | "Answers come from my notes, with the page and the exact quote." |
| 40-46 s | Switch to Tamil (needs a Groq key) | "The same answer in Tamil, same citations." |
| 46-54 s | Mock paper, then Plan | "A mock paper from real questions, and a plan counted back from exam day." |
| 54-60 s | Share link | "And my classmates get the question bank, not my notes." |

## Not yet verified

- Groq replies were tried on the synthetic samples only (28 December 2026). The quote check proves a quote exists, not
  that it supports the claim: one page replacement answer added a detail that the notes do not state. A second model check
  was added for this; it adds one Groq request to each answered question.
- Tamil translation quality, and Tamil questions end to end with a real model.
- Supabase sign-in and database (JWT checks are tested with a locally generated key).
- Any deployment. The API image was built and answered `/health` locally, but has not run on a host.
- Real university papers. The question splitter expects numbering like `6. (a) ... (13)` with `PART A` headings; unread
  pages are flagged in the Files tab. Two-column layouts, tables and Tamil-language PDFs are untested.
- The video is not recorded.
