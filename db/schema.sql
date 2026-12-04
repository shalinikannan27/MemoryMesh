create table if not exists memories (
  id uuid primary key,
  subject text not null,
  attribute text not null,
  value text not null,
  context text not null default 'global',
  source text not null,
  source_trust real not null default 0.5,
  confidence real not null default 0.5,
  valid_from date not null,
  valid_to date,
  status text not null default 'current'
    check (status in ('current','historical','suspect','rejected')),
  depends_on uuid[] not null default '{}',
  raw_text text not null,
  created_at timestamptz not null default now()
);

create table if not exists decisions (
  id bigserial primary key,
  new_id uuid references memories(id),
  old_id uuid references memories(id),
  action text not null,
  reason text not null,
  created_at timestamptz not null default now()
);

-- block Supabase's public REST API; the app connects directly
alter table memories enable row level security;
alter table decisions enable row level security;
