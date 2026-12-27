import hashlib
import secrets
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from datetime import date
from typing import Literal
from uuid import UUID

from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from psycopg.types.json import Jsonb
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import config, db, mock, planner, topics
from .answer import answer
from .auth import current_user
from .embed import make_embedder
from .llm import LLMError, make_llm

MAX_UPLOAD = 20 * 1024 * 1024
LLM_CALLS_PER_MINUTE = 10  # per user; Groq's free plan is small and shared by everyone


class NewSubject(BaseModel):
    name: str = Field(min_length=1, max_length=120)


class Question(BaseModel):
    question: str = Field(min_length=1, max_length=1000)
    lang: Literal["en", "ta"] = "en"


class Rename(BaseModel):
    name: str = Field(min_length=1, max_length=120)


class Section(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    count: int = Field(ge=1, le=50)
    marks: int = Field(ge=1, le=100)
    choice: bool = False


class Format(BaseModel):
    sections: list[Section] = Field(min_length=1, max_length=10)


class MockRequest(BaseModel):
    seed: int = Field(default=1, ge=0, le=2**31)


class PlanRequest(BaseModel):
    exam_date: date
    hours_per_day: float = Field(default=4, gt=0, le=16)
    today: date | None = None  # the browser's date; the server may be in another timezone


class DbCache:
    """Every model reply is stored: the free plan allows about 100 requests a day."""

    def __init__(self, pool):
        self.pool = pool

    def get(self, key):
        with self.pool.connection() as conn:
            row = conn.execute("select reply from llm_cache where key = %s", [key]).fetchone()
        return row and row["reply"]

    def __setitem__(self, key, reply):
        with self.pool.connection() as conn:
            conn.execute("insert into llm_cache (key, reply) values (%s, %s) on conflict do nothing", [key, Jsonb(reply)])


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def not_found():
    return HTTPException(404, "Not found")


def create_app(database_url: str | None = None, embedder=None, llm=None) -> FastAPI:
    url = database_url or config.database_url()

    @asynccontextmanager
    async def lifespan(app):
        with db.connect(url) as conn:
            db.apply_schema(conn)
        app.state.embedder = embedder or make_embedder()
        # The cache has its own pool: a request holding a connection while it waits on the model
        # must not queue behind other requests for a second one.
        with db.pool(url, 10) as app.state.pool, db.pool(url, 2) as cache_pool:
            app.state.llm = llm or make_llm(DbCache(cache_pool))
            yield

    app = FastAPI(title="PaperPilot", lifespan=lifespan)
    origins = [o.strip() for o in config.get("WEB_ORIGIN", "http://localhost:3000").split(",")]

    @app.middleware("http")
    async def reject_cross_site_writes(request: Request, call_next):
        # The dev user needs no token, so a foreign web page must not be able to post to us.
        length = request.headers.get("content-length", "")
        if length.isdigit() and int(length) > MAX_UPLOAD + 1024 * 1024:  # before the body is spooled to disk
            return JSONResponse({"detail": "PDF is larger than 20 MB"}, 413)
        origin = request.headers.get("origin")
        if request.method not in ("GET", "HEAD", "OPTIONS") and origin and origin not in origins:
            return JSONResponse({"detail": "Origin not allowed"}, 403)
        return await call_next(request)

    app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["*"], allow_headers=["*"])
    app.add_middleware(TrustedHostMiddleware,
                       allowed_hosts=config.get("ALLOWED_HOSTS", "localhost,127.0.0.1").split(","))

    def get_conn():
        with app.state.pool.connection() as conn:
            yield conn

    def own_subject(subject_id: UUID, user: UUID = Depends(current_user), conn=Depends(get_conn)) -> dict:
        row = conn.execute("select * from subjects where id = %s and owner = %s", [subject_id, user]).fetchone()
        if not row:
            raise not_found()
        return row

    # shortcut: counts live in this process. With more than one API instance, move them to Postgres.
    recent: dict[UUID, deque] = defaultdict(deque)

    tickets: dict[str, tuple[UUID, UUID, float]] = {}  # one upload each; same single-process limit as above

    def llm_quota(user: UUID = Depends(current_user), conn=Depends(get_conn)):
        now, calls = time.monotonic(), recent[user]
        while calls and now - calls[0] > 60:
            calls.popleft()
        if len(calls) >= LLM_CALLS_PER_MINUTE:
            raise HTTPException(429, "Too many requests. Wait a minute and try again.")
        calls.append(now)
        used = conn.execute(
            "insert into llm_usage (owner, day, calls) values (%s, current_date, 1) on conflict (owner, day)"
            " do update set calls = llm_usage.calls + 1 returning calls", [user]).fetchone()["calls"]
        if used > int(config.get("LLM_DAILY_LIMIT", "50")):
            raise HTTPException(429, "Daily limit reached. Try again tomorrow.")

    def uploader(subject_id: UUID, request: Request, conn=Depends(get_conn)) -> dict:
        """Signed-in owner, or a ticket the owner asked for: large files skip the web app's proxy."""
        ticket = request.headers.get("x-upload-ticket")
        if not ticket:
            return own_subject(subject_id, current_user(request), conn)
        owner, subject, expires = tickets.pop(ticket, (None, None, 0))
        if subject != subject_id or expires < time.monotonic():
            raise HTTPException(401, "Upload ticket is invalid or expired")
        return {"id": subject, "owner": owner}

    @app.post("/subjects/{subject_id}/upload-ticket", status_code=201)
    def upload_ticket(subject=Depends(own_subject)):
        for old in [t for t, (_, _, expires) in tickets.items() if expires < time.monotonic()]:
            tickets.pop(old, None)
        ticket = secrets.token_urlsafe(32)
        tickets[ticket] = (subject["owner"], subject["id"], time.monotonic() + 60)
        return {"ticket": ticket}

    @app.get("/health")
    def health(conn=Depends(get_conn)):
        conn.execute("select 1")
        return {"ok": True, "llm": "demo" if app.state.llm.demo else "groq"}

    @app.get("/subjects")
    def list_subjects(user=Depends(current_user), conn=Depends(get_conn)):
        return conn.execute("select id, name from subjects where owner = %s order by created_at", [user]).fetchall()

    @app.post("/subjects", status_code=201)
    def create_subject(body: NewSubject, user=Depends(current_user), conn=Depends(get_conn)):
        return conn.execute("insert into subjects (owner, name) values (%s, %s) returning id, name",
                            [user, body.name.strip()]).fetchone()

    @app.get("/subjects/{subject_id}/documents")
    def list_documents(subject=Depends(own_subject), conn=Depends(get_conn)):
        return conn.execute(
            "select id, kind, filename, status, error, pages, unparsed_pages from documents"
            " where subject_id = %s order by created_at", [subject["id"]]).fetchall()

    @app.post("/subjects/{subject_id}/documents", status_code=201)
    def upload(response: Response, kind: Literal["paper", "notes"] = Form(), file: UploadFile = File(),
               subject=Depends(uploader), conn=Depends(get_conn)):
        data = file.file.read(MAX_UPLOAD + 1)
        if len(data) > MAX_UPLOAD:
            raise HTTPException(413, "PDF is larger than 20 MB")
        if not data.startswith(b"%PDF-"):
            raise HTTPException(415, "Only PDF files are accepted")
        digest = hashlib.sha256(data).hexdigest()
        stored = conn.execute(
            "select coalesce(sum(octet_length(d.content)), 0) as bytes from documents d join subjects s"
            " on s.id = d.subject_id where s.owner = %s and not (d.subject_id = %s and d.sha256 = %s)",
            [subject["owner"], subject["id"], digest]).fetchone()["bytes"]
        limit = int(config.get("STORAGE_LIMIT_MB", "200"))
        if stored + len(data) > limit * 1024 * 1024:
            raise HTTPException(413, f"Storage limit of {limit} MB reached. Delete a file first.")
        row = conn.execute(
            "insert into documents (subject_id, kind, filename, sha256, content) values (%s,%s,%s,%s,%s)"
            " on conflict (subject_id, sha256) do nothing returning id, status",
            [subject["id"], kind, (file.filename or "upload.pdf")[-200:], digest, data]).fetchone()
        if row:
            return row
        response.status_code = 200
        return conn.execute("select id, status from documents where subject_id = %s and sha256 = %s",
                            [subject["id"], digest]).fetchone()

    @app.delete("/documents/{document_id}", status_code=204)
    def delete_document(document_id: UUID, user=Depends(current_user), conn=Depends(get_conn)):
        row = conn.execute(
            "delete from documents d using subjects s where d.id = %s and s.id = d.subject_id and s.owner = %s"
            " returning d.id", [document_id, user]).fetchone()
        if not row:
            raise not_found()

    @app.exception_handler(LLMError)
    def llm_error(request, error):
        return JSONResponse({"detail": str(error)}, 503)

    @app.post("/subjects/{subject_id}/ask", dependencies=[Depends(llm_quota)])
    def ask(body: Question, subject=Depends(own_subject), conn=Depends(get_conn)):
        return answer(conn, subject["id"], body.question, body.lang, app.state.llm, app.state.embedder)

    @app.get("/subjects/{subject_id}/topics")
    def get_topics(subject=Depends(own_subject), conn=Depends(get_conn)):
        return topics.report(conn, subject["id"])

    @app.post("/subjects/{subject_id}/topics/rebuild", dependencies=[Depends(llm_quota)])
    def rebuild_topics(subject=Depends(own_subject), conn=Depends(get_conn)):
        topics.rebuild(conn, subject["id"], app.state.llm, topics.threshold(app.state.embedder))
        return topics.report(conn, subject["id"])

    @app.patch("/topics/{topic_id}")
    def rename_topic(topic_id: UUID, body: Rename, user=Depends(current_user), conn=Depends(get_conn)):
        row = conn.execute(
            "update topics t set name = %s, renamed = true from subjects s where t.id = %s and s.id = t.subject_id"
            " and s.owner = %s returning t.id, t.name", [body.name.strip(), topic_id, user]).fetchone()
        if not row:
            raise not_found()
        return row

    def paper_format(conn, subject) -> dict:
        if subject["format"]:
            return subject["format"]
        rows = conn.execute(
            "select label, section, marks, choice_group from questions where document_id = (select d.id from documents d"
            " where d.subject_id = %s and d.kind = 'paper' and d.status = 'ready'"
            " order by d.created_at desc, d.filename desc limit 1) order by id", [subject["id"]]).fetchall()
        return mock.format_of(rows)

    @app.get("/subjects/{subject_id}/format")
    def get_format(subject=Depends(own_subject), conn=Depends(get_conn)):
        return paper_format(conn, subject)

    @app.put("/subjects/{subject_id}/format")
    def put_format(body: Format, subject=Depends(own_subject), conn=Depends(get_conn)):
        conn.execute("update subjects set format = %s where id = %s", [Jsonb(body.model_dump()), subject["id"]])
        return body

    @app.post("/subjects/{subject_id}/mock")
    def mock_paper(body: MockRequest, subject=Depends(own_subject), conn=Depends(get_conn)):
        fmt = paper_format(conn, subject)
        if not fmt["sections"]:
            raise HTTPException(422, "Upload a past paper or set the paper format first")
        questions = conn.execute(
            "select q.id, q.marks, q.text, q.topic_id, t.name as topic from questions q"
            " left join topics t on t.id = q.topic_id where q.subject_id = %s", [subject["id"]]).fetchall()
        return mock.build(fmt, questions, body.seed)

    @app.post("/subjects/{subject_id}/plan")
    def revision_plan(body: PlanRequest, subject=Depends(own_subject), conn=Depends(get_conn)):
        found = topics.report(conn, subject["id"])["topics"]
        if body.exam_date <= (body.today or date.today()):
            raise HTTPException(422, "The exam date must be after today")
        if (body.exam_date - (body.today or date.today())).days > 366:
            raise HTTPException(422, "Pick an exam date within a year")
        if not found:
            raise HTTPException(422, "Group the questions into topics first")
        return planner.plan(found, body.today or date.today(), body.exam_date, body.hours_per_day)

    @app.post("/subjects/{subject_id}/shares", status_code=201)
    def create_share(subject=Depends(own_subject), conn=Depends(get_conn)):
        token = secrets.token_urlsafe(32)
        row = conn.execute("insert into shares (subject_id, token_hash) values (%s, %s) returning id, created_at",
                           [subject["id"], token_hash(token)]).fetchone()
        return row | {"token": token}  # shown once; only the hash is stored

    @app.get("/subjects/{subject_id}/shares")
    def list_shares(subject=Depends(own_subject), conn=Depends(get_conn)):
        return conn.execute("select id, created_at from shares where subject_id = %s and revoked_at is null"
                            " order by created_at", [subject["id"]]).fetchall()

    @app.delete("/shares/{share_id}", status_code=204)
    def revoke_share(share_id: UUID, user=Depends(current_user), conn=Depends(get_conn)):
        row = conn.execute("update shares h set revoked_at = now() from subjects s where h.id = %s and s.id = h.subject_id"
                           " and s.owner = %s and h.revoked_at is null returning h.id", [share_id, user]).fetchone()
        if not row:
            raise not_found()

    @app.get("/shared/{token}")
    def shared_bank(token: str, conn=Depends(get_conn)):
        row = conn.execute("select s.id, s.name from shares h join subjects s on s.id = h.subject_id"
                           " where h.token_hash = %s and h.revoked_at is null", [token_hash(token)]).fetchone()
        if not row:
            raise not_found()
        # Question bank only: no notes, no files, no file names.
        fields = ("label", "marks", "text")
        return {"subject": row["name"], "topics": [
            {"name": t["name"], "frequency": t["frequency"], "weight": t["weight"],
             "questions": [{k: q[k] for k in fields} for q in t["questions"]]}
            for t in topics.report(conn, row["id"])["topics"]]}

    return app
