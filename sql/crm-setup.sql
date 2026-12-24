-- 앱주문관리(admin/) 서버 준비 — 판매허브(hyemarket-tax) Supabase 프로젝트에 적용됨 (2026-12-04)
-- 새 표만 추가해요. 기존 판매허브 표(hub_*, ledger*)는 건드리지 않아요. 여러 번 실행해도 안전.
-- 볼 수 있는 사람: hub_members 에서 role='owner' 인 계정(혜)만.
create or replace function public.crm_is_owner() returns boolean
language sql stable security definer set search_path = public as $$
  select exists(select 1 from public.hub_members m where m.user_id = auth.uid() and m.role = 'owner');
$$;
revoke all on function public.crm_is_owner() from public, anon;
grant execute on function public.crm_is_owner() to authenticated;

create table if not exists public.crm_customers (
  id uuid primary key default gen_random_uuid(),
  data jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create table if not exists public.crm_settings (
  id int primary key default 1 check (id = 1),
  data jsonb not null default '{}'::jsonb,
  updated_at timestamptz not null default now()
);
create or replace function public.crm_touch() returns trigger language plpgsql set search_path = public as $$
begin new.updated_at = now(); return new; end $$;
drop trigger if exists crm_customers_touch on public.crm_customers;
create trigger crm_customers_touch before update on public.crm_customers for each row execute function public.crm_touch();
drop trigger if exists crm_settings_touch on public.crm_settings;
create trigger crm_settings_touch before update on public.crm_settings for each row execute function public.crm_touch();

alter table public.crm_customers enable row level security;
alter table public.crm_settings enable row level security;
revoke all on public.crm_customers, public.crm_settings from anon;
grant select, insert, update, delete on public.crm_customers, public.crm_settings to authenticated;

drop policy if exists crm_customers_owner on public.crm_customers;
create policy crm_customers_owner on public.crm_customers for all to authenticated
  using ((select public.crm_is_owner())) with check ((select public.crm_is_owner()));
drop policy if exists crm_settings_owner on public.crm_settings;
create policy crm_settings_owner on public.crm_settings for all to authenticated
  using ((select public.crm_is_owner())) with check ((select public.crm_is_owner()));

do $$ begin
  if not exists (select 1 from pg_publication_tables where pubname='supabase_realtime' and tablename='crm_customers') then
    alter publication supabase_realtime add table public.crm_customers;
  end if;
exception when undefined_object then null; end $$;

-- ===== 판매 페이지 신청서 (2026-12-04 적용) =====
-- 신청서 함: 누구나 crm_apply()로 넣기만 가능, 읽기·고치기는 owner(혜)만. 앱주문관리가 열릴 때 고객으로 자동 등록(status new → done)
create table if not exists public.crm_applications (
  id uuid primary key default gen_random_uuid(),
  created_at timestamptz not null default now(),
  shop_name text not null, name text not null, phone text not null, plan text not null,
  source text not null default '', message text not null default '', page text not null default '',
  ip_hash text not null default '', status text not null default 'new', customer_id uuid
);
create index if not exists crm_applications_new_idx on public.crm_applications (status, created_at);
create index if not exists crm_applications_ip_idx on public.crm_applications (ip_hash, created_at);
create index if not exists crm_applications_phone_idx on public.crm_applications (phone, created_at);
alter table public.crm_applications enable row level security;
revoke all on public.crm_applications from anon;
grant select, update, delete on public.crm_applications to authenticated;
drop policy if exists crm_applications_owner on public.crm_applications;
create policy crm_applications_owner on public.crm_applications for all to authenticated
  using ((select public.crm_is_owner())) with check ((select public.crm_is_owner()));
-- crm_apply: 칸 길이·전화번호·종류 확인, 숨은 칸(봇) 무시, 같은 번호 10분 1번, 같은 곳 1시간 5건·전체 1시간 60건
-- (함수 본문은 Supabase 마이그레이션 crm_applications_form 과 같아요)

-- ===== 신청서 문항 추가 (2026-12-04, 마이그레이션 crm_apply_platforms_orders) =====
alter table public.crm_applications add column if not exists platforms text not null default '';
alter table public.crm_applications add column if not exists daily_orders text not null default '';
-- crm_apply 가 p_platforms·p_orders 를 더 받아요 (예전 8칸 호출도 그대로 동작). daily_orders 는 정해진 4구간만 저장

-- ===== 오더 SIMPLE 신청 (2026-12-09, 마이그레이션 crm_apply_simple_plan) =====
-- crm_apply 의 종류(p_plan)에 'simple' 추가: ('trial','simple','basics','pro','consult'). 나머지 본문은 그대로

-- ===== 오더 ZERO 신청 (2026-12-24, 마이그레이션 crm_apply_zero_plan) =====
-- crm_apply 의 종류(p_plan)에 'zero' 추가: ('trial','zero','simple','basics','pro','consult'). 나머지 본문은 그대로
