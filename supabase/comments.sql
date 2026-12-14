-- Designpete website: public comments on the four Perspectives pages.
-- Paste this whole block into Supabase → SQL Editor → New query → Run.

create table if not exists public.comments (
  id         bigint generated always as identity primary key,
  page       text        not null check (page in ('markets-bazaars','cities-urban-life','india-indianness','brand-bengaluru')),
  name       text        not null default '' check (char_length(name) <= 60),
  body       text        not null check (char_length(btrim(body)) between 1 and 1200),
  created_at timestamptz not null default now()
);

create index if not exists comments_page_created_idx on public.comments (page, created_at desc);

alter table public.comments enable row level security;

-- Anyone can read comments.
drop policy if exists "comments are public" on public.comments;
create policy "comments are public" on public.comments
  for select to anon, authenticated using (true);

-- Anyone can post, no login. Checks above limit length and pages.
drop policy if exists "anyone can post" on public.comments;
create policy "anyone can post" on public.comments
  for insert to anon, authenticated with check (true);

-- Visitors can only read and add, never edit or delete.
revoke all on public.comments from anon, authenticated;
grant select, insert on public.comments to anon, authenticated;
grant select (id, page, name, body, created_at) on public.comments to anon, authenticated;
