-- ═══════════════════════════════════════════════════════════════
--  기존 업체 오더 DB → 업체 오더 PRO 업그레이드 (토마토·찌누네·러브유어룩용)
--  · 이미 있는 주문·고객 데이터는 그대로 두고, PRO에 필요한 것만 더해요
--  · 여러 번 실행해도 안전해요 (if not exists)
--  · 업체 Supabase → SQL Editor 에 통째로 붙여넣고 Run
-- ═══════════════════════════════════════════════════════════════

-- 1) 주문·휴지통: 판매채널(channel), 출고 방법(ship: 0 택배 · 1 위탁 · 2 바로출고)
alter table public.orders add column if not exists channel text not null default '';
alter table public.orders add column if not exists ship smallint not null default 0;
alter table public.trash  add column if not exists channel text not null default '';
alter table public.trash  add column if not exists ship smallint not null default 0;

-- 2) 택배센터 주소록 (업체별로 분리)
create table if not exists public.parcel_customers (
  id text primary key default gen_random_uuid()::text,
  shop_id text not null default public.my_shop() references public.shops(id) on delete cascade,
  name text not null default '', nick text not null default '', phone text not null default '',
  zip text not null default '', address text not null default '', address_detail text not null default '',
  memo text not null default '', order_count integer not null default 1,
  is_regular boolean not null default false, is_keep boolean not null default false,
  tracking text not null default '', shipped_at timestamptz,
  applied jsonb not null default '[]'::jsonb, history jsonb not null default '[]'::jsonb,
  created_at timestamptz not null default now(), updated_at timestamptz not null default now()
);
create index if not exists parcel_customers_shop_nick  on public.parcel_customers (shop_id, nick);
create index if not exists parcel_customers_shop_phone on public.parcel_customers (shop_id, phone);
alter table public.parcel_customers enable row level security;
drop policy if exists "내 업체 데이터" on public.parcel_customers;
create policy "내 업체 데이터" on public.parcel_customers for all to authenticated
  using (shop_id = public.my_shop()) with check (shop_id = public.my_shop());
revoke all on public.parcel_customers from anon;
grant select, insert, update, delete on public.parcel_customers to authenticated;
do $$ begin
  if not exists (select 1 from pg_publication_tables where pubname='supabase_realtime' and schemaname='public' and tablename='parcel_customers') then
    alter publication supabase_realtime add table public.parcel_customers;
  end if;
end $$;

-- 3) 전체 기간 미입금 합계 (거파고객별 누적액)
create or replace function public.unpaid_totals_all()
returns table(customer_name text, total bigint, cnt bigint)
language sql stable set search_path to 'public' as $$
  select o.customer_name, coalesce(sum(o.quantity::bigint * o.unit_price),0)::bigint, count(*)::bigint
  from public.orders o
  where o.shop_id = public.my_shop() and o.is_paid = false and o.is_card = false
  group by o.customer_name
$$;

-- 4) 많이 팔린 상품 TOP 10
create or replace function public.product_totals(since bigint default 0)
returns table(product_number text, qty bigint, total bigint)
language sql stable set search_path to 'public' as $$
  select trim(o.product_number), sum(o.quantity)::bigint, coalesce(sum(o.quantity::bigint * o.unit_price),0)::bigint
  from public.orders o
  where o.shop_id = public.my_shop()
    and coalesce(o.created_at,0) >= since
    and o.unit_price >= 0
    and coalesce(o.product_number,'') <> '' and o.product_number <> '🚚 택배비'
  group by trim(o.product_number)
$$;

revoke execute on function public.unpaid_totals_all() from anon, public;
revoke execute on function public.product_totals(bigint) from anon, public;
grant execute on function public.unpaid_totals_all() to authenticated;
grant execute on function public.product_totals(bigint) to authenticated;

notify pgrst, 'reload schema';
