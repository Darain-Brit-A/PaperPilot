create extension if not exists vector;

create table if not exists subjects (
  id uuid primary key default gen_random_uuid(),
  owner uuid not null,
  name text not null,
  format jsonb,
  created_at timestamptz not null default now()
);

create table if not exists documents (
  id uuid primary key default gen_random_uuid(),
  subject_id uuid not null references subjects on delete cascade,
  kind text not null check (kind in ('paper', 'notes')),
  filename text not null,
  sha256 text not null,
  content bytea not null,
  status text not null default 'queued' check (status in ('queued', 'processing', 'ready', 'failed')),
  error text,
  pages int,
  unparsed_pages int[] not null default '{}',
  attempts int not null default 0,
  claimed_at timestamptz,
  created_at timestamptz not null default now(),
  unique (subject_id, sha256)
);

create table if not exists chunks (
  id bigint generated always as identity primary key,
  document_id uuid not null references documents on delete cascade,
  subject_id uuid not null references subjects on delete cascade,
  page int not null,
  text text not null,
  embedding vector(384) not null,
  tsv tsvector generated always as (to_tsvector('english', text)) stored
);
create index if not exists chunks_subject on chunks (subject_id);

create table if not exists topics (
  id uuid primary key default gen_random_uuid(),
  subject_id uuid not null references subjects on delete cascade,
  name text not null,
  renamed boolean not null default false
);

create table if not exists questions (
  id bigint generated always as identity primary key,
  subject_id uuid not null references subjects on delete cascade,
  document_id uuid not null references documents on delete cascade,
  label text not null,
  section text,
  marks int,
  page int not null,
  choice_group text,
  text text not null,
  embedding vector(384) not null,
  topic_id uuid references topics on delete set null
);
create index if not exists questions_subject on questions (subject_id);

create table if not exists shares (
  id uuid primary key default gen_random_uuid(),
  subject_id uuid not null references subjects on delete cascade,
  token_hash text not null unique,
  created_at timestamptz not null default now(),
  revoked_at timestamptz
);

create table if not exists llm_cache (
  key text primary key,
  reply jsonb not null,
  created_at timestamptz not null default now()
);

create table if not exists llm_usage (
  owner uuid not null,
  day date not null,
  calls int not null,
  primary key (owner, day)
);

-- Postgres does not index foreign keys itself; cascading deletes and owner lookups need these.
create index if not exists subjects_owner on subjects (owner);
create index if not exists chunks_document on chunks (document_id);
create index if not exists topics_subject on topics (subject_id);
create index if not exists questions_document on questions (document_id);
create index if not exists questions_topic on questions (topic_id);
create index if not exists shares_subject on shares (subject_id);

-- RLS on with no policies: Supabase's public REST API can read nothing; the backend connects as owner.
alter table subjects enable row level security;
alter table documents enable row level security;
alter table chunks enable row level security;
alter table topics enable row level security;
alter table questions enable row level security;
alter table shares enable row level security;
alter table llm_cache enable row level security;
alter table llm_usage enable row level security;
