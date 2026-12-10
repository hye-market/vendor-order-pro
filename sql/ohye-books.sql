-- 오더혜 판매 전용 가계부·세무 장부 (판매허브 서버 hyemarket-tax = qiftxoamhjptmxrhnqnd)
-- 혜마켓 장부(ledger·ledger_fixed·hub_docs)와 완전히 따로예요. 오더혜 관리(app/admin.html)의 「돈 관리」가 이 표만 써요.
-- 추가만 (기존 표는 건드리지 않음). 열람·쓰기 = 판매허브 대표(owner) 계정만 (crm_is_owner, 주문관리와 같은 규칙)
-- 2026-12-10 적용

create table if not exists public.ohye_ledger (
  id uuid primary key default gen_random_uuid(),
  d date not null,
  kind text not null check (kind in ('in','out')),
  cat text not null,
  amount bigint not null,
  memo text default '',
  fixed_id uuid,
  created_by uuid default auth.uid(),
  created_at timestamptz not null default now(),
  pay text not null default '',
  proof text not null default '',
  vendor text not null default '',
  free boolean not null default false,
  source text not null default 'manual',   -- manual · fixed · order(= 주문관리 입금 자동)
  ref text unique                            -- 자동 반영 줄의 출처 (주문관리 입금 id)
);
create index if not exists ohye_ledger_d on public.ohye_ledger (d);

create table if not exists public.ohye_ledger_fixed (
  id uuid primary key default gen_random_uuid(),
  name text not null,
  cat text not null,
  amount bigint not null,
  day integer not null default 1,
  active boolean not null default true,
  created_at timestamptz not null default now(),
  proof text not null default '카드'
);

create table if not exists public.ohye_docs (
  id text primary key,
  body jsonb not null,
  updated_by uuid,
  updated_at timestamptz not null default now()
);

-- 자동 반영 기록 (화면 「관리 자동 반영 · ○분 전」) — 함수로만 읽고 써요
create table if not exists public.ohye_sync_log (
  id integer primary key default 1 check (id = 1),
  at timestamptz not null default now(),
  rows integer not null default 0,
  total bigint not null default 0,
  unpaid bigint not null default 0
);
alter table public.ohye_sync_log enable row level security;
revoke all on public.ohye_sync_log from anon, authenticated;

alter table public.ohye_ledger enable row level security;
alter table public.ohye_ledger_fixed enable row level security;
alter table public.ohye_docs enable row level security;

drop policy if exists ohye_ledger_owner on public.ohye_ledger;
create policy ohye_ledger_owner on public.ohye_ledger for all to authenticated
  using ((select public.crm_is_owner())) with check ((select public.crm_is_owner()) and source <> 'order');
drop policy if exists ohye_ledger_fixed_owner on public.ohye_ledger_fixed;
create policy ohye_ledger_fixed_owner on public.ohye_ledger_fixed for all to authenticated
  using ((select public.crm_is_owner())) with check ((select public.crm_is_owner()));
drop policy if exists ohye_docs_owner on public.ohye_docs;
create policy ohye_docs_owner on public.ohye_docs for all to authenticated
  using ((select public.crm_is_owner())) with check ((select public.crm_is_owner()));

revoke all on public.ohye_ledger, public.ohye_ledger_fixed, public.ohye_docs from anon;
grant select, insert, update, delete on public.ohye_ledger, public.ohye_ledger_fixed, public.ohye_docs to authenticated;

-- 주문관리 입금 → 가계부 매출 (자동 줄은 source='order', 화면에서 못 고침). 보낸 목록으로 통째로 바꿔요(중복 없음)
create or replace function public.ohye_books_sync(p_rows jsonb, p_unpaid bigint default 0)
returns jsonb language plpgsql security definer set search_path = public as $$
declare n int; t bigint;
begin
  if not public.crm_is_owner() then raise exception 'not owner'; end if;
  if jsonb_typeof(p_rows) <> 'array' then raise exception 'rows'; end if;
  delete from public.ohye_ledger l where l.source = 'order'
    and not exists (select 1 from jsonb_array_elements(p_rows) r where r->>'ref' = l.ref);
  insert into public.ohye_ledger (ref, d, kind, cat, amount, memo, pay, vendor, source, created_by)
  select r->>'ref', (r->>'d')::date, 'in', left(coalesce(r->>'cat','오더혜 이용료'), 40), (r->>'amount')::bigint,
         left(coalesce(r->>'memo',''), 200), left(coalesce(r->>'pay','계좌이체'), 20), left(coalesce(r->>'vendor',''), 60), 'order', auth.uid()
  from jsonb_array_elements(p_rows) r
  where r->>'ref' is not null and (r->>'d') ~ '^\d{4}-\d{2}-\d{2}$' and coalesce((r->>'amount')::bigint, 0) <> 0
  on conflict (ref) do update set d = excluded.d, cat = excluded.cat, amount = excluded.amount, memo = excluded.memo,
    pay = excluded.pay, vendor = excluded.vendor
    where (ohye_ledger.d, ohye_ledger.cat, ohye_ledger.amount, ohye_ledger.memo, ohye_ledger.pay, ohye_ledger.vendor)
      is distinct from (excluded.d, excluded.cat, excluded.amount, excluded.memo, excluded.pay, excluded.vendor);
  select count(*), coalesce(sum(amount), 0) into n, t from public.ohye_ledger where source = 'order';
  insert into public.ohye_sync_log (id, at, rows, total, unpaid) values (1, now(), n, t, coalesce(p_unpaid, 0))
  on conflict (id) do update set at = now(), rows = excluded.rows, total = excluded.total, unpaid = excluded.unpaid;
  return jsonb_build_object('ok', true, 'rows', n, 'total', t, 'unpaid', coalesce(p_unpaid, 0));
end $$;

create or replace function public.ohye_sync_status()
returns table(at timestamptz, total bigint, unpaid bigint) language sql stable security definer set search_path = public as $$
  select at, total, unpaid from public.ohye_sync_log where id = 1 and public.crm_is_owner()
$$;
revoke all on function public.ohye_books_sync(jsonb, bigint), public.ohye_sync_status() from public, anon;
grant execute on function public.ohye_books_sync(jsonb, bigint), public.ohye_sync_status() to authenticated;

-- 화면 실시간 반영 (세무 ↔ 가계부)
do $$ begin
  if not exists (select 1 from pg_publication_tables where pubname='supabase_realtime' and tablename='ohye_ledger') then
    alter publication supabase_realtime add table public.ohye_ledger; end if;
  if not exists (select 1 from pg_publication_tables where pubname='supabase_realtime' and tablename='ohye_docs') then
    alter publication supabase_realtime add table public.ohye_docs; end if;
end $$;
