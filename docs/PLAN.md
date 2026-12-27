# PaperPilot plan

Merged from three independent proposals: Karpathy guidelines, Superpowers and Matt Pocock skills.

## What was taken from whom

| Idea | From |
|---|---|
| Quotes verified in code; chunks never cross a page | all three |
| Hybrid retrieval (vector + full text, reciprocal rank fusion) | all three |
| Docling runs in a local worker; the hosted API has no torch | Karpathy, Superpowers |
| `documents.status` is the job queue (no jobs table) | Karpathy |
| Frequency = distinct papers, Weight = share of marks | Matt Pocock |
| Glossary, deep modules, few seams, pure planner | Matt Pocock |
| Mock paper is selected by code from real questions, seeded | Matt Pocock, Superpowers |
| Tamil is a second pass over the verified English answer | Karpathy, Matt Pocock |
| Retrieval scorecard with real numbers in the README | all three |
| Red-green tasks, one commit per task | Superpowers |

## Glossary
- **Subject**: one course; owns everything below.
- **Document**: uploaded PDF, kind `paper` or `notes`.
- **Chunk**: citable span of notes on exactly one page.
- **Question**: one answerable item of a paper (label, marks, page, optional choice group).
- **Topic**: named group of questions.
- **Frequency**: number of distinct papers containing a topic. **Weight**: its share of total marks.
- **Paper format**: sections, question counts, marks each, choice rules.
- **Question bank**: questions and topics only. Never notes or files.

## Architecture
```
Next.js ──> FastAPI (torch-free) ──> Postgres + pgvector <── worker (Docling, OCR)
                    └──> Groq
```
- One Python package `paperpilot`, two entry points: api and worker. Docling is an optional `worker` dependency group.
- Uploaded PDF bytes live in Postgres (`bytea`, 20 MB cap), so no file-storage layer.
- Worker claims `queued` documents with `FOR UPDATE SKIP LOCKED`.
- Plain SQL with psycopg. No ORM, no LangChain.
- Seams, each real + fake: LLM (Groq | extractive fake, UI shows "demo mode"), embedder (FastEmbed bge-small | hash), parser (Docling | fixture).
- Models: `openai/gpt-oss-120b` for answers, `openai/gpt-oss-20b` for bulk work; both configurable. Cache every reply; assume about 100 requests/day.
- Auth: Supabase JWT (verified via JWKS) in production; fixed dev user locally, refused when `APP_ENV=production`. Every query filters by owner. RLS on with no policies.

## Behaviour rules
- Answer: LLM returns `{answerable, claims:[{text, chunk_id, quote}]}`. A claim survives only if the chunk was retrieved and the normalised quote occurs in it. No surviving claim means "Not in your notes". Page numbers come from the database.
- Tamil: translate the question to English, retrieve and verify in English, then translate claim text only. Citations and quotes are unchanged.
- Questions: regex splitting of numbering, marks, parts and OR; unparsed pages are flagged, not guessed.
- Topics: cluster question embeddings; one LLM call names all clusters; user renames survive re-runs.
- Mock paper: fills the format exactly from real questions, or names the shortfall. Same seed, same paper.
- Planner: pure function; nothing on or after exam day; last days are revision; topics that do not fit are listed.
- Share: revocable read-only link, only the token hash stored.

## Layout
```
backend/  pyproject.toml  schema.sql  paperpilot/  tests/  evals/
web/      Next.js + Tailwind
samples/  synthetic papers and notes, one image-only scan (no real university material)
docker-compose.yml  README.md  GLOSSARY.md
```

## Build order and checks
| # | Slice | Check |
|---|---|---|
| 0 | Scaffold, schema, `/health` | tests and web build pass with no secrets |
| 1 | Sample PDFs, upload, worker, chunking | known phrase stored on the right page; same file twice is one document; corrupt PDF becomes `failed` |
| 2 | Hybrid retrieval, cited answers | invented quote rejected; off-topic question refused; another subject's chunk never returned |
| 3 | Question extraction, topics, chart | exact labels and marks on samples; topic asked twice in one paper has frequency 1 |
| 4 | Mock paper, planner | marks equal the format; exam tomorrow and past date handled |
| 5 | Tamil, sharing | identical citations in both languages; revoked link is 404; shared payload has no notes |
| 6 | Eval script, README, deploy config | README numbers come from an actual run |

## Not verifiable without the owner's accounts
Real Groq replies, Tamil quality, Supabase auth, deployment, and the 60-second video.
