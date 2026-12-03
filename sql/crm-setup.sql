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
