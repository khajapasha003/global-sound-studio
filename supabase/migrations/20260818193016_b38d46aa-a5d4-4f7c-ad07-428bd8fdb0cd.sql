drop table if exists public.mla_rollout;

create table public.mla_rollout (
    id uuid primary key default gen_random_uuid(),
    song_id uuid references public.songs(id) on delete cascade,
    stage integer not null default 0,
    retention_score float,
    notes text,
    created_at timestamptz default now(),
    updated_at timestamptz default now()
);

grant select, insert, update, delete on public.mla_rollout to authenticated;
grant all on public.mla_rollout to service_role;

alter table public.mla_rollout enable row level security;

create policy "Admin full access on mla_rollout"
on public.mla_rollout
for all
to authenticated
using (true);