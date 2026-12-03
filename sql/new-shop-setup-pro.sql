-- ═══════════════════════════════════════════════════════════════
--  업체 오더 PRO — 새 업체 설치 SQL (빈 Supabase 프로젝트에 1번 실행)
--  바꿀 곳: 맨 아래 「업체 등록」의 업체 ID·업체명, 사장 계정 이메일
--  테이블 11 · 보안정책 14 · 함수 7 · 실시간 동기화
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
  public.unpaid_totals_all(), public.product_totals(bigint), public.storage_usage() to authenticated;

-- ── 실시간 동기화 ──
do $$ declare t text; begin
  foreach t in array array['orders','trash','customers','customer_totals','memos','product_costs','sales_archive','shop_config','parcel_customers'] loop
    if not exists (select 1 from pg_publication_tables where pubname='supabase_realtime' and schemaname='public' and tablename=t) then
      execute format('alter publication supabase_realtime add table public.%I', t);
    end if;
  end loop;
end $$;

-- ═══ 업체 등록 (여기만 바꿔요) ═══
-- 1) Authentication → Users → Add user 로 사장 계정을 먼저 만들어요
--    이메일: <아이디>@liveorder.local 또는 업체 이메일
--    4자리 비밀번호라면 lo-<4자리>-pin 으로 넣어요 (앱이 자동으로 바꿔 보내요)
insert into public.shops (id, name) values ('SHOP_ID', 'SHOP_NAME') on conflict (id) do update set name = excluded.name;
insert into public.members (user_id, shop_id, role, login_id)
  select id, 'SHOP_ID', 'owner', split_part(email, '@', 1) from auth.users where email = 'OWNER_EMAIL'
  on conflict (user_id) do update set shop_id = excluded.shop_id, role = 'owner';

notify pgrst, 'reload schema';
