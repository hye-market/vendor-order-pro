-- ═══════════════════════════════════════════════════════════════
--  업체 오더 PRO — 새 업체 설치 SQL (빈 Supabase 프로젝트에 1번 실행)
--  바꿀 곳: 맨 아래 「업체 등록」의 업체 ID·업체명, 사장 계정 이메일
--  테이블 15 · 보안정책 18 · 함수 10 · 실시간 동기화 · 가계부
-- ═══════════════════════════════════════════════════════════════
create extension if not exists pgcrypto;

create table if not exists public.shops (
  id text primary key, name text not null, created_at timestamptz not null default now());
create table if not exists public.members (
  user_id uuid primary key references auth.users(id) on delete cascade,
  shop_id text not null references public.shops(id) on delete cascade,
  role text not null default 'staff', login_id text);

-- 내 업체·내 역할 (보안정책에서 씀)
create or replace function public.my_shop() returns text
language sql stable security definer set search_path to 'public' as $$
  select shop_id from public.members where user_id = auth.uid() $$;
create or replace function public.my_role() returns text
language sql stable security definer set search_path to 'public' as $$
  select role from public.members where user_id = auth.uid() $$;

create table if not exists public.orders (
  id uuid primary key default gen_random_uuid(),
  shop_id text not null references public.shops(id) on delete cascade,
  date text not null, customer_name text not null,
  product_number text not null default '', size text not null default '',
  quantity integer not null default 1, unit_price bigint not null default 0,
  is_paid boolean not null default false, is_card boolean not null default false,
  created_at bigint, channel text not null default '', ship smallint not null default 0);
create index if not exists orders_shop_date on public.orders (shop_id, date);

create table if not exists public.trash (
  id uuid primary key, shop_id text not null references public.shops(id) on delete cascade,
  date text not null, customer_name text not null,
  product_number text not null default '', size text not null default '',
  quantity integer not null default 1, unit_price bigint not null default 0,
  is_paid boolean not null default false, is_card boolean not null default false,
  created_at bigint, deleted_at bigint, channel text not null default '', ship smallint not null default 0);
alter table public.orders add column if not exists unit text not null default '';   -- 수량 단위 개·장·세트 (sql/qty-unit.sql)
alter table public.trash  add column if not exists unit text not null default '';

create table if not exists public.customers (
  shop_id text not null references public.shops(id) on delete cascade, name text not null,
  phone text not null default '', address text not null default '', memo text not null default '',
  updated_at bigint, primary key (shop_id, name));
create table if not exists public.customer_totals (
  shop_id text not null references public.shops(id) on delete cascade, customer_name text not null,
  total bigint not null default 0, updated_at bigint, primary key (shop_id, customer_name));
create table if not exists public.memos (
  shop_id text not null references public.shops(id) on delete cascade, date text not null,
  text text not null default '', updated_at bigint, primary key (shop_id, date));
create table if not exists public.product_costs (
  shop_id text not null references public.shops(id) on delete cascade, product text not null,
  cost bigint not null default 0, primary key (shop_id, product));
create table if not exists public.sales_archive (
  shop_id text not null references public.shops(id) on delete cascade, month_key text not null,
  day integer not null, total bigint not null default 0, primary key (shop_id, month_key, day));
create table if not exists public.shop_config (
  shop_id text primary key references public.shops(id) on delete cascade,
  data jsonb not null default '{}'::jsonb, updated_at bigint);
create table if not exists public.parcel_customers (
  id text primary key default gen_random_uuid()::text,
  shop_id text not null default public.my_shop() references public.shops(id) on delete cascade,
  name text not null default '', nick text not null default '', phone text not null default '',
  zip text not null default '', address text not null default '', address_detail text not null default '',
  memo text not null default '', order_count integer not null default 1,
  is_regular boolean not null default false, is_keep boolean not null default false,
  tracking text not null default '', shipped_at timestamptz,
  applied jsonb not null default '[]'::jsonb, history jsonb not null default '[]'::jsonb,
  created_at timestamptz not null default now(), updated_at timestamptz not null default now());
create index if not exists parcel_customers_shop_nick  on public.parcel_customers (shop_id, nick);
create index if not exists parcel_customers_shop_phone on public.parcel_customers (shop_id, phone);

-- ── 보안정책: 로그인한 사람은 자기 업체 데이터만 ──
do $$ declare t text; begin
  foreach t in array array['shops','members','orders','trash','customers','customer_totals','memos','product_costs','sales_archive','shop_config','parcel_customers'] loop
    execute format('alter table public.%I enable row level security', t);
  end loop;
  foreach t in array array['orders','trash','customers','customer_totals','memos','product_costs','sales_archive','parcel_customers'] loop
    execute format('drop policy if exists "내 업체 데이터" on public.%I', t);
    execute format('create policy "내 업체 데이터" on public.%I for all to authenticated using (shop_id = public.my_shop()) with check (shop_id = public.my_shop())', t);
  end loop;
end $$;
drop policy if exists "내 업체 보기" on public.shops;
create policy "내 업체 보기" on public.shops for select to authenticated using (id = public.my_shop());
drop policy if exists "keepalive 보기" on public.shops;
create policy "keepalive 보기" on public.shops for select to anon using (true);
drop policy if exists "내 계정 보기" on public.members;
create policy "내 계정 보기" on public.members for select to authenticated using (user_id = auth.uid());
drop policy if exists "설정 보기" on public.shop_config;
create policy "설정 보기" on public.shop_config for select to authenticated using (shop_id = public.my_shop());
drop policy if exists "설정 쓰기" on public.shop_config;
create policy "설정 쓰기" on public.shop_config for insert to authenticated with check (shop_id = public.my_shop() and public.my_role() = 'owner');
drop policy if exists "설정 고치기" on public.shop_config;
create policy "설정 고치기" on public.shop_config for update to authenticated using (shop_id = public.my_shop() and public.my_role() = 'owner') with check (shop_id = public.my_shop() and public.my_role() = 'owner');

-- ── 계산 함수 ──
create or replace function public.order_totals_before(cutoff text)
returns table(customer_name text, total bigint, cnt bigint)
language sql stable set search_path to 'public' as $$
  select o.customer_name, coalesce(sum(o.quantity::bigint * o.unit_price),0)::bigint, count(*)::bigint
  from public.orders o where o.shop_id = public.my_shop() and o.date < cutoff group by o.customer_name $$;
create or replace function public.unpaid_totals_year(yy text)
returns table(customer_name text, total bigint, cnt bigint)
language sql stable set search_path to 'public' as $$
  select o.customer_name, coalesce(sum(o.quantity::bigint * o.unit_price),0)::bigint, count(*)::bigint
  from public.orders o where o.shop_id = public.my_shop() and o.is_paid = false and o.is_card = false
    and o.date like yy || '-%' group by o.customer_name $$;
create or replace function public.unpaid_totals_all()
returns table(customer_name text, total bigint, cnt bigint)
language sql stable set search_path to 'public' as $$
  select o.customer_name, coalesce(sum(o.quantity::bigint * o.unit_price),0)::bigint, count(*)::bigint
  from public.orders o where o.shop_id = public.my_shop() and o.is_paid = false and o.is_card = false
  group by o.customer_name $$;
create or replace function public.product_totals(since bigint default 0)
returns table(product_number text, qty bigint, total bigint)
language sql stable set search_path to 'public' as $$
  select trim(o.product_number), sum(o.quantity)::bigint, coalesce(sum(o.quantity::bigint * o.unit_price),0)::bigint
  from public.orders o
  where o.shop_id = public.my_shop() and coalesce(o.created_at,0) >= since and o.unit_price >= 0
    and coalesce(o.product_number,'') <> '' and o.product_number <> '🚚 택배비'
  group by trim(o.product_number) $$;
-- 📡 채널별 월·연 매출 그래프: 불러오지 않은 지난 주문의 월×채널 합계 (추가만)
create or replace function public.channel_month_totals(before text default null)
returns table(ym text, channel text, total bigint, qty bigint)
language sql stable set search_path to 'public' as $$
  with o as (
    select o.date, coalesce(trim(o.channel), '') ch, o.quantity::bigint q, o.unit_price p, o.product_number pn
    from public.orders o
    where o.shop_id = public.my_shop() and o.date ~ '^\d{2}-\d{2}-\d{2}$' and (before is null or o.date < before)
  ), a as ( -- 예전 매출 보관(일 합계) 중 주문이 없는 날만
    select right(s.month_key, 5) || '-' || lpad(s.day::text, 2, '0') as d, s.total
    from public.sales_archive s
    where s.shop_id = public.my_shop() and s.month_key ~ '^\d{4}-\d{2}$'
  )
  select left(date, 5), ch, coalesce(sum(q * p), 0)::bigint,
         coalesce(sum(case when coalesce(pn,'') <> '🚚 택배비' and p >= 0 then q else 0 end), 0)::bigint
  from o group by 1, 2
  union all
  select left(a.d, 5), '', sum(a.total)::bigint, 0::bigint from a
  where (before is null or a.d < before)
    and not exists (select 1 from public.orders x where x.shop_id = public.my_shop() and x.date = a.d)
  group by 1 $$;
create or replace function public.storage_usage() returns json
language sql stable security definer set search_path to 'public' as $$
  select json_build_object('db_bytes', pg_database_size(current_database()),
    'orders', (select count(*) from public.orders where shop_id = public.my_shop()),
    'trash',  (select count(*) from public.trash  where shop_id = public.my_shop()))
  where public.my_shop() is not null $$;

-- ── 권한: 로그인 안 한 사람(anon)은 업체 목록 '보기'만 (keepalive용) ──
revoke all on all tables in schema public from anon;
revoke all on all functions in schema public from anon, public;
grant select on public.shops to anon;
grant select on public.shops, public.members to authenticated;
grant select, insert, update, delete on public.orders, public.trash, public.customers, public.customer_totals,
  public.memos, public.product_costs, public.sales_archive, public.parcel_customers to authenticated;
grant select, insert, update on public.shop_config to authenticated;
grant execute on function public.my_shop(), public.my_role(), public.order_totals_before(text), public.unpaid_totals_year(text),
  public.unpaid_totals_all(), public.product_totals(bigint), public.storage_usage(), public.channel_month_totals(text) to authenticated;

-- ── 실시간 동기화 ──
do $$ declare t text; begin
  foreach t in array array['orders','trash','customers','customer_totals','memos','product_costs','sales_archive','shop_config','parcel_customers'] loop
    if not exists (select 1 from pg_publication_tables where pubname='supabase_realtime' and schemaname='public' and tablename=t) then
      execute format('alter publication supabase_realtime add table public.%I', t);
    end if;
  end loop;
end $$;

-- ═══ 가계부 ═══ (sql/ledger-addon.sql 과 같은 내용)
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


-- ═══ 업체 등록 (여기만 바꿔요) ═══
-- 1) Authentication → Users → Add user 로 사장 계정을 먼저 만들어요
--    이메일: <아이디>@liveorder.local 또는 업체 이메일
--    4자리 비밀번호라면 lo-<4자리>-pin 으로 넣어요 (앱이 자동으로 바꿔 보내요)
insert into public.shops (id, name) values ('SHOP_ID', 'SHOP_NAME') on conflict (id) do update set name = excluded.name;
insert into public.members (user_id, shop_id, role, login_id)
  select id, 'SHOP_ID', 'owner', split_part(email, '@', 1) from auth.users where email = 'OWNER_EMAIL'
  on conflict (user_id) do update set shop_id = excluded.shop_id, role = 'owner';

notify pgrst, 'reload schema';
