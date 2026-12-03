-- ═══════════════════════════════════════════════════════════════
--  업체 오더 PRO — 가계부 (ledger.html) 서버 준비
--  · 업체 자기 서버에만 저장 (혜마켓 장부와 섞이지 않음)
--  · 오더 매출은 동기화 없이 바로 계산: 입금·카드 체크된 주문 + 하루 정리·초기화로 지운 주문 보관분
--  · 여러 번 실행해도 안전해요
-- ═══════════════════════════════════════════════════════════════

-- 1) 가계부 내역 (직접 넣은 매출·지출, 고정비로 넣은 지출)
create table if not exists public.ledger (
  id uuid primary key default gen_random_uuid(),
  shop_id text not null default public.my_shop() references public.shops(id) on delete cascade,
  d date not null, kind text not null check (kind in ('in','out')),
  cat text not null default '기타', amount bigint not null default 0, memo text not null default '',
  pay text not null default '', proof text not null default '', vendor text not null default '',
  free boolean not null default false, source text not null default 'manual', fixed_id uuid,
  created_by uuid default auth.uid(), created_at timestamptz not null default now());
create index if not exists ledger_shop_d on public.ledger (shop_id, d);

-- 2) 고정비 (매달 나가는 돈)
create table if not exists public.ledger_fixed (
  id uuid primary key default gen_random_uuid(),
  shop_id text not null default public.my_shop() references public.shops(id) on delete cascade,
  name text not null default '', cat text not null default '기타', amount bigint not null default 0,
  day integer not null default 1, active boolean not null default true, proof text not null default '카드',
  created_at timestamptz not null default now());

-- 3) 가계부 설정 (매출처·지출 항목)
create table if not exists public.ledger_docs (
  shop_id text not null default public.my_shop() references public.shops(id) on delete cascade,
  id text not null, body jsonb not null default '{}'::jsonb, updated_at timestamptz not null default now(),
  primary key (shop_id, id));

-- 4) 지운 주문 매출 보관 (하루 정리·당월/전체 초기화로 지워도 가계부엔 남게)
create table if not exists public.ledger_order_archive (
  shop_id text not null references public.shops(id) on delete cascade,
  d date not null, pay text not null, amount bigint not null default 0, n integer not null default 0,
  primary key (shop_id, d, pay));

create or replace function public.archive_deleted_order() returns trigger
language plpgsql security definer set search_path to 'public' as $$
begin
  if not (old.is_paid or old.is_card) then return old; end if;                 -- 입금 전 주문은 매출 아님
  if exists (select 1 from public.trash t where t.id = old.id) then return old; end if; -- 휴지통(실수 삭제)은 빼기
  if old.date !~ '^\d\d-\d\d-\d\d$' then return old; end if;
  insert into public.ledger_order_archive as a (shop_id, d, pay, amount, n)
  values (old.shop_id, to_date('20' || old.date, 'YYYY-MM-DD'), case when old.is_card then '카드' else '계좌이체' end,
          old.quantity::bigint * old.unit_price, 1)
  on conflict (shop_id, d, pay) do update set amount = a.amount + excluded.amount, n = a.n + 1;
  return old;
end $$;
drop trigger if exists trg_archive_deleted_order on public.orders;
create trigger trg_archive_deleted_order after delete on public.orders for each row execute function public.archive_deleted_order();

-- 5) 오더 매출 (날짜·결제별) — 가계부가 바로 읽어요
create or replace function public.ledger_order_sales(p_from date, p_to date)
returns table(d date, pay text, amount bigint, n integer)
language sql stable set search_path to 'public' as $$
  with x as (
    select to_date('20' || o.date, 'YYYY-MM-DD') dd, case when o.is_card then '카드' else '계좌이체' end pp,
           o.quantity::bigint * o.unit_price v, 1 c
    from public.orders o
    where o.shop_id = public.my_shop() and (o.is_paid or o.is_card) and o.date ~ '^\d\d-\d\d-\d\d$'
    union all
    select a.d, a.pay, a.amount, a.n from public.ledger_order_archive a where a.shop_id = public.my_shop()
  )
  select dd, pp, sum(v)::bigint, sum(c)::int from x where dd between p_from and p_to group by dd, pp order by 1, 2
$$;

-- 6) 입금 전(미입금) 오더 합계 — 가계부에 '입금 전 ○원 제외'로 보여 줘요
create or replace function public.ledger_order_unpaid(p_from date, p_to date)
returns bigint language sql stable set search_path to 'public' as $$
  select coalesce(sum(o.quantity::bigint * o.unit_price), 0)::bigint from public.orders o
  where o.shop_id = public.my_shop() and not o.is_paid and not o.is_card and o.date ~ '^\d\d-\d\d-\d\d$'
    and to_date('20' || o.date, 'YYYY-MM-DD') between p_from and p_to
$$;

-- 보안: 자기 업체 것만
alter table public.ledger enable row level security;
alter table public.ledger_fixed enable row level security;
alter table public.ledger_docs enable row level security;
alter table public.ledger_order_archive enable row level security;
do $$ declare t text; begin
  foreach t in array array['ledger','ledger_fixed','ledger_docs'] loop
    execute format('drop policy if exists "내 업체 데이터" on public.%I', t);
    execute format('create policy "내 업체 데이터" on public.%I for all to authenticated using (shop_id = public.my_shop()) with check (shop_id = public.my_shop())', t);
  end loop;
end $$;
drop policy if exists "내 업체 보기" on public.ledger_order_archive;
create policy "내 업체 보기" on public.ledger_order_archive for select to authenticated using (shop_id = public.my_shop());

revoke all on public.ledger, public.ledger_fixed, public.ledger_docs, public.ledger_order_archive from anon;
grant select, insert, update, delete on public.ledger, public.ledger_fixed, public.ledger_docs to authenticated;
grant select on public.ledger_order_archive to authenticated;
revoke execute on function public.ledger_order_sales(date, date), public.ledger_order_unpaid(date, date), public.archive_deleted_order() from anon, public;
grant execute on function public.ledger_order_sales(date, date), public.ledger_order_unpaid(date, date) to authenticated;

notify pgrst, 'reload schema';
