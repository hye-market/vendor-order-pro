-- 오더혜 셀러헬퍼식 (서버 하나에 여러 업체) — live-order 서버에 「추가만」 하는 설정
-- 앱 하나(orderhye.github.io/app/)에 아이디로 로그인 → 그 아이디의 업체·판(basics/PRO)으로 자동 연결
-- 혜(관리자)는 app/admin.html 에서 업체 추가·PRO 전환·정지·비밀번호·사용량·보안 점검·백업 내려받기
-- 칸 지우기·이름 바꾸기 없음 (CLAUDE.md 5번). 다시 실행해도 안전해요.

-- 1) 업체 목록에 칸 추가
alter table public.shops add column if not exists hub boolean not null default false;      -- 앱 로그인으로 들어오는 업체
alter table public.shops add column if not exists edition text;                              -- basics / pro
alter table public.shops add column if not exists billing text not null default 'monthly';  -- monthly / free
alter table public.shops add column if not exists paused boolean not null default false;    -- 이용료 미납 등으로 정지
alter table public.shops add column if not exists note text;                                 -- 혜 메모 (입금일 등)
alter table public.shops add column if not exists paid_until date;                           -- 이용료 낸 기간 (기록용)
do $$ begin
  if not exists (select 1 from pg_constraint where conname = 'shops_edition_chk') then
    alter table public.shops add constraint shops_edition_chk check (edition is null or edition in ('basics','pro'));
  end if;
  if not exists (select 1 from pg_constraint where conname = 'shops_billing_chk') then
    alter table public.shops add constraint shops_billing_chk check (billing in ('monthly','free'));
  end if;
end $$;

-- 체험상점 20개는 앱 로그인으로도 들어올 수 있게
update public.shops set hub = true, billing = 'free', note = coalesce(note, '체험'),
  edition = case when id like 'demo-p%' then 'pro' else 'basics' end
 where id ~ '^demo-[bp][0-9]{2}$';

-- 2) 관리자(혜)
create table if not exists public.hub_admins (user_id uuid primary key references auth.users(id) on delete cascade);
alter table public.hub_admins enable row level security;
revoke all on public.hub_admins from anon, authenticated;
insert into public.hub_admins(user_id) select id from auth.users where email = 'hye-market@naver.com' on conflict do nothing;

create or replace function public.is_hub_admin() returns boolean
language sql stable security definer set search_path = public as $$
  select exists (select 1 from public.hub_admins where user_id = auth.uid())
$$;

-- 3) 정지된 업체는 서버가 데이터를 내주지 않아요 (화면을 우회해도 막힘)
create or replace function public.my_shop() returns text
language sql stable security definer set search_path to 'public' as $$
  select m.shop_id from public.members m
   where m.user_id = auth.uid()
     and not exists (select 1 from public.shops s where s.id = m.shop_id and s.paused)
$$;

-- 4) 잠금 규칙을 「한 번만 계산」으로 (같은 뜻, 주문이 많아도 빠르게)
do $$ declare p record; q text; w text; begin
  for p in select tablename, policyname, qual, with_check from pg_policies
            where schemaname = 'public'
              and (coalesce(qual,'') ~ 'my_shop\(\)|my_role\(\)' or coalesce(with_check,'') ~ 'my_shop\(\)|my_role\(\)')
              and coalesce(qual,'') || coalesce(with_check,'') !~* 'select my_(shop|role)\(\)' loop
    q := regexp_replace(regexp_replace(p.qual, 'my_shop\(\)', '(select my_shop())', 'g'), 'my_role\(\)', '(select my_role())', 'g');
    w := regexp_replace(regexp_replace(p.with_check, 'my_shop\(\)', '(select my_shop())', 'g'), 'my_role\(\)', '(select my_role())', 'g');
    if p.qual is not null and p.with_check is not null then
      execute format('alter policy %I on public.%I using (%s) with check (%s)', p.policyname, p.tablename, q, w);
    elsif p.qual is not null then
      execute format('alter policy %I on public.%I using (%s)', p.policyname, p.tablename, q);
    else
      execute format('alter policy %I on public.%I with check (%s)', p.policyname, p.tablename, w);
    end if;
  end loop;
end $$;

-- 5) 로그인한 사람의 업체 (앱 입구가 씀)
create or replace function public.hub_me() returns json
language sql stable security definer set search_path = public as $$
  select json_build_object(
    'shop', m.shop_id, 'name', s.name, 'edition', s.edition, 'hub', coalesce(s.hub, false),
    'paused', coalesce(s.paused, false), 'admin', public.is_hub_admin())
  from public.members m left join public.shops s on s.id = m.shop_id
  where m.user_id = auth.uid()
$$;

-- 6) 관리자 함수 (혜만)
create or replace function public._hub_guard() returns void
language plpgsql stable security definer set search_path = public as $$
begin
  if not public.is_hub_admin() then raise exception '관리자만 쓸 수 있어요' using errcode = '42501'; end if;
end $$;

create or replace function public.hub_shops() returns json
language plpgsql stable security definer set search_path = public, auth as $$
declare r json; now_ms bigint := (extract(epoch from now()) * 1000)::bigint;
begin
  perform public._hub_guard();
  select coalesce(json_agg(x order by x.demo, x.created_at desc), '[]'::json) into r from (
    select s.id, s.name, s.edition, s.billing, s.paused, s.note, s.paid_until, s.created_at,
           (s.id ~ '^demo-') as demo,
           (select string_agg(m.login_id, ', ') from public.members m where m.shop_id = s.id) as logins,
           (select max(u.last_sign_in_at) from public.members m join auth.users u on u.id = m.user_id where m.shop_id = s.id) as last_login,
           (select count(*) from public.orders o where o.shop_id = s.id) as orders,
           (select count(*) from public.orders o where o.shop_id = s.id and o.created_at > now_ms - 30::bigint*86400000) as orders_30d,
           (select max(o.created_at) from public.orders o where o.shop_id = s.id) as last_order_ms
      from public.shops s where s.hub) x;
  return r;
end $$;

create or replace function public.hub_usage() returns json
language plpgsql stable security definer set search_path = public as $$
begin
  perform public._hub_guard();
  return json_build_object(
    'db_bytes', pg_database_size(current_database()),
    'limit_bytes', 500 * 1024 * 1024,
    'orders_all', (select count(*) from public.orders),
    'orders_hub', (select count(*) from public.orders o join public.shops s on s.id = o.shop_id and s.hub and s.id !~ '^demo-'),
    'shops_hub', (select count(*) from public.shops where hub and id !~ '^demo-'),
    'shops_paused', (select count(*) from public.shops where hub and paused and id !~ '^demo-'),
    'monthly_due', (select coalesce(sum(case edition when 'pro' then 9900 else 4900 end), 0)
                      from public.shops where hub and not paused and billing = 'monthly' and id !~ '^demo-'),
    'last_backup', (select max(created_at) from storage.objects where bucket_id = 'hub-backups'));
end $$;

-- 새 업체: 업체 코드·이름·아이디·숫자 4자리·판·요금
create or replace function public.hub_add_shop(p_id text, p_name text, p_login text, p_pin text, p_edition text, p_billing text default 'monthly')
returns json language plpgsql security definer set search_path = public, extensions, auth as $$
declare uid uuid; em text;
begin
  perform public._hub_guard();
  p_id := lower(trim(p_id)); p_login := lower(trim(coalesce(nullif(p_login, ''), p_id))); p_name := trim(p_name);
  if p_id !~ '^[a-z][a-z0-9-]{1,29}$' then raise exception '업체 코드는 영문 소문자로 시작, 소문자·숫자·- 2~30자예요'; end if;
  if p_id ~ '^demo' or p_id in ('basic','hyemarket','hub','admin','app','tomato','jjinune','loveyourlook') then raise exception '「%」는 쓸 수 없는 업체 코드예요', p_id; end if;
  if p_login !~ '^[a-z][a-z0-9._-]{1,29}$' or p_login ~ '^(basic|pro)[0-9]{2}$' then raise exception '아이디는 영문 소문자로 시작, 2~30자예요'; end if;
  if p_name = '' or length(p_name) > 30 or p_name ~ '[<>"&`$\\]' then raise exception '업체 이름을 확인해 주세요 (30자까지, 특수문자 < > " & 제외)'; end if;
  if p_pin !~ '^[0-9]{4}$' then raise exception '비밀번호는 숫자 4자리예요'; end if;
  if p_edition not in ('basics','pro') then raise exception 'basics 또는 pro'; end if;
  if p_billing not in ('monthly','free') then raise exception '월정액 또는 무료'; end if;
  if exists (select 1 from public.shops where id = p_id) then raise exception '「%」 업체 코드는 이미 있어요', p_id; end if;
  em := p_login || '@liveorder.local';
  if exists (select 1 from auth.users where email = em) then raise exception '「%」 아이디는 이미 있어요', p_login; end if;

  insert into public.shops(id, name, hub, edition, billing) values (p_id, p_name, true, p_edition, p_billing);
  uid := gen_random_uuid();
  insert into auth.users(instance_id, id, aud, role, email, encrypted_password, email_confirmed_at,
                         raw_app_meta_data, raw_user_meta_data, created_at, updated_at,
                         confirmation_token, email_change, email_change_token_new, recovery_token)
  values ('00000000-0000-0000-0000-000000000000', uid, 'authenticated', 'authenticated', em,
          crypt('lo-' || p_pin || '-pin', gen_salt('bf')), now(),
          '{"provider":"email","providers":["email"]}', '{}', now(), now(), '', '', '', '');
  insert into auth.identities(provider_id, user_id, identity_data, provider, last_sign_in_at, created_at, updated_at)
  values (uid::text, uid, jsonb_build_object('sub', uid::text, 'email', em, 'email_verified', true), 'email', now(), now(), now());
  insert into public.members(user_id, shop_id, role, login_id) values (uid, p_id, 'owner', p_login);
  return json_build_object('shop', p_id, 'login', p_login);
end $$;

create or replace function public.hub_set_shop(p_id text, p_name text default null, p_edition text default null,
  p_billing text default null, p_paused boolean default null, p_note text default null, p_paid_until date default null)
returns json language plpgsql security definer set search_path = public as $$
begin
  perform public._hub_guard();
  if not exists (select 1 from public.shops where id = p_id and hub) then raise exception '업체를 찾을 수 없어요'; end if;
  if p_name is not null and (trim(p_name) = '' or length(p_name) > 30 or p_name ~ '[<>"&`$\\]') then raise exception '업체 이름을 확인해 주세요'; end if;
  if p_edition is not null and p_edition not in ('basics','pro') then raise exception 'basics 또는 pro'; end if;
  if p_billing is not null and p_billing not in ('monthly','free') then raise exception '월정액 또는 무료'; end if;
  update public.shops set
    name = coalesce(trim(p_name), name), edition = coalesce(p_edition, edition), billing = coalesce(p_billing, billing),
    paused = coalesce(p_paused, paused), note = case when p_note is null then note else nullif(trim(p_note), '') end,
    paid_until = coalesce(p_paid_until, paid_until)
   where id = p_id;
  return (select row_to_json(s) from public.shops s where id = p_id);
end $$;

create or replace function public.hub_set_pin(p_id text, p_pin text)
returns text language plpgsql security definer set search_path = public, extensions, auth as $$
declare uid uuid; lg text;
begin
  perform public._hub_guard();
  if p_pin !~ '^[0-9]{4}$' then raise exception '비밀번호는 숫자 4자리예요'; end if;
  select m.user_id, m.login_id into uid, lg from public.members m join public.shops s on s.id = m.shop_id and s.hub
   where m.shop_id = p_id and m.role = 'owner' limit 1;
  if uid is null then raise exception '업체 사장님 계정을 찾을 수 없어요'; end if;
  update auth.users set encrypted_password = crypt('lo-' || p_pin || '-pin', gen_salt('bf')), updated_at = now() where id = uid;
  delete from auth.sessions where user_id = uid;        -- 예전 기기는 다시 로그인
  delete from auth.refresh_tokens where user_id = uid::text;
  return lg;
end $$;

-- 보안 점검: 업체 칸(shop_id)이 있는 모든 표가 잠겨 있는지
create or replace function public.hub_audit() returns json
language plpgsql stable security definer set search_path = public as $$
declare probs text[] := '{}'; t record; pub text[] := array['live_products','live_rooms','live_settings','live_chat'];
begin
  perform public._hub_guard();
  for t in select c.relname, c.relrowsecurity, c.oid from pg_class c join pg_namespace n on n.oid = c.relnamespace
            where n.nspname = 'public' and c.relkind = 'r'
              and exists (select 1 from information_schema.columns k where k.table_schema = 'public' and k.table_name = c.relname and k.column_name = 'shop_id') loop
    if not t.relrowsecurity then probs := probs || (t.relname || ': 잠금(RLS) 꺼짐'); end if;
    if has_table_privilege('anon', t.oid, 'select') and not t.relname = any(pub) then probs := probs || (t.relname || ': 로그인 안 한 사람도 읽기 가능'); end if;
    if has_table_privilege('authenticated', t.oid, 'select') and not exists (
         select 1 from pg_policies p where p.schemaname = 'public' and p.tablename = t.relname
           and (coalesce(p.qual,'') || coalesce(p.with_check,'')) ~ 'my_shop|auth\.uid\(\)') then
      probs := probs || (t.relname || ': 업체별 잠금 규칙 없음');
    end if;
    if exists (select 1 from pg_policies p where p.schemaname = 'public' and p.tablename = t.relname
                and 'authenticated' = any(p.roles) and p.cmd in ('ALL','SELECT') and coalesce(p.qual,'') in ('true','')
                and not t.relname = any(pub)) then
      probs := probs || (t.relname || ': 모든 업체에 열린 규칙 있음');
    end if;
  end loop;
  return json_build_object('ok', cardinality(probs) = 0, 'problems', probs, 'checked_at', now());
end $$;

-- 백업 내려받기 (한 업체 또는 전체 앱 업체) — 표마다 모아서 돌려줘요
create or replace function public.hub_export(p_id text default null) returns json
language plpgsql stable security definer set search_path = public as $$
declare ids text[]; res jsonb := jsonb_build_object('exported_at', now()); part jsonb; t text;
  tabs text[] := array['shops','members','shop_config','orders','trash','customers','customer_totals','memos','product_costs',
                       'sales_archive','parcel_customers','ledger','ledger_fixed','ledger_docs','ledger_archive'];
begin
  perform public._hub_guard();
  select array_agg(id) into ids from public.shops where hub and id !~ '^demo-' and (p_id is null or id = p_id);
  ids := coalesce(ids, '{}');
  foreach t in array tabs loop
    execute format('select coalesce(jsonb_agg(to_jsonb(x)), ''[]''::jsonb) from public.%I x where %I = any($1)',
                   t, case t when 'shops' then 'id' else 'shop_id' end) into part using ids;
    res := res || jsonb_build_object(t, part);
  end loop;
  return res;
end $$;

revoke all on function public.is_hub_admin(), public._hub_guard(), public.hub_me(), public.hub_shops(), public.hub_usage(),
  public.hub_add_shop(text,text,text,text,text,text), public.hub_set_shop(text,text,text,text,boolean,text,date),
  public.hub_set_pin(text,text), public.hub_audit(), public.hub_export(text) from public, anon;
grant execute on function public.hub_me(), public.hub_shops(), public.hub_usage(),
  public.hub_add_shop(text,text,text,text,text,text), public.hub_set_shop(text,text,text,text,boolean,text,date),
  public.hub_set_pin(text,text), public.hub_audit(), public.hub_export(text) to authenticated;
grant execute on function public.is_hub_admin() to authenticated;

-- 7) 매일 자동 백업 (supabase/functions/hub-backup) — 비공개 저장소, 14일 보관
insert into storage.buckets (id, name, public, file_size_limit) values ('hub-backups', 'hub-backups', false, 52428800) on conflict (id) do nothing;
grant select on public.shops, public.members, public.shop_config, public.orders, public.trash, public.customers, public.customer_totals,
  public.memos, public.product_costs, public.sales_archive, public.parcel_customers, public.ledger, public.ledger_fixed, public.ledger_docs,
  public.ledger_archive, public.live_settings, public.live_rooms, public.live_products, public.live_customers, public.live_orders,
  public.live_order_items to service_role;
-- select cron.schedule('hub-backup-daily', '17 18 * * *', $$select public.ai_fn_call('hub-backup')$$);   -- 03:17 한국 (한 번만)

-- 8) 바뀐 주문만 받기(전송량 아끼기): 주문마다 서버 시각(ms) 자동 기록
alter table public.orders add column if not exists updated_at bigint;
update public.orders set updated_at = coalesce(nullif(created_at, 0), (extract(epoch from now()) * 1000)::bigint) where updated_at is null;
alter table public.orders alter column updated_at set default (extract(epoch from clock_timestamp()) * 1000)::bigint;
create or replace function public.orders_touch_updated_at() returns trigger language plpgsql set search_path = public as $$
begin new.updated_at := (extract(epoch from clock_timestamp()) * 1000)::bigint; return new; end $$;
revoke all on function public.orders_touch_updated_at() from public, anon, authenticated;
drop trigger if exists orders_touch_updated_at on public.orders;
create trigger orders_touch_updated_at before insert or update on public.orders for each row execute function public.orders_touch_updated_at();
create index if not exists orders_shop_updated_idx on public.orders (shop_id, updated_at);
create index if not exists orders_shop_date_idx on public.orders (shop_id, date);

notify pgrst, 'reload schema';


-- ═══ 2026-12-08 추가: 오더혜 통합 관리(주문관리+관리) — 업체 삭제 · 체험상점 설정 · 체험 계정 초기화 버튼 ═══
-- (추가만. 다시 실행해도 안전)

-- 9) 지운 업체 보관함: 지우기 직전 데이터 전체를 30일 보관 (실수로 지웠을 때 Claude가 되살릴 수 있게)
--    업체 칸(shop_id)이 없는 표라 hub_audit 대상 아님. 서버만 읽고 씀(관리자 함수로만).
create table if not exists public.hub_deleted_shops (
  id bigserial primary key,
  deleted_id text not null,
  name text,
  snapshot jsonb not null,
  deleted_at timestamptz not null default now());
alter table public.hub_deleted_shops enable row level security;
revoke all on public.hub_deleted_shops from anon, authenticated;
grant select on public.hub_deleted_shops to service_role;

-- 10) 업체 삭제 (혜만) — 업체 코드를 한 번 더 적어야 지워져요. 데모·체험 계정·기존 업체는 못 지움
create or replace function public.hub_delete_shop(p_id text, p_confirm text) returns json
language plpgsql security definer set search_path = public, auth as $$
declare nm text; snap json; t text; uids uuid[];
begin
  perform public._hub_guard();
  if p_id is null or p_confirm is distinct from p_id then raise exception '업체 코드를 똑같이 적어야 지워져요'; end if;
  if p_id ~ '^demo' or p_id in ('basic','hyemarket') then raise exception '데모·체험 계정·혜마켓은 지울 수 없어요'; end if;
  select name into nm from public.shops where id = p_id and hub;
  if nm is null then raise exception '앱 업체 목록에 없는 코드예요'; end if;
  snap := public.hub_export(p_id);
  insert into public.hub_deleted_shops(deleted_id, name, snapshot) values (p_id, nm, snap::jsonb);
  delete from public.hub_deleted_shops where deleted_at < now() - interval '30 days';
  select array_agg(user_id) into uids from public.members where shop_id = p_id;
  for t in select c.relname from pg_class c join pg_namespace n on n.oid = c.relnamespace
            where n.nspname = 'public' and c.relkind = 'r' and c.relname not in ('shops','members')
              and exists (select 1 from information_schema.columns k where k.table_schema = 'public' and k.table_name = c.relname and k.column_name = 'shop_id') loop
    execute format('delete from public.%I where shop_id = $1', t) using p_id;
  end loop;
  delete from public.members where shop_id = p_id;
  -- 다른 업체에도 들어가 있는 계정은 남겨요
  delete from auth.users u where u.id = any(coalesce(uids, '{}')) and not exists (select 1 from public.members m where m.user_id = u.id);
  delete from public.shops where id = p_id;
  return json_build_object('deleted', p_id, 'name', nm);
end $$;

-- 11) 체험상점(데모용 demo·basic + 체험용 demo-b01~·demo-p01~) 설정 보기·바꾸기
create or replace function public._hub_demo_id(p_id text) returns boolean
language sql immutable set search_path = public as $$ select p_id in ('demo','basic') or p_id ~ '^demo-[bp][0-9]{2}$' $$;

create or replace function public.hub_demo_get() returns json
language plpgsql stable security definer set search_path = public as $$
begin
  perform public._hub_guard();
  return (select coalesce(json_agg(json_build_object(
      'id', s.id, 'name', s.name, 'kind', case when s.id in ('demo','basic') then 'demo' else 'trial' end,
      'edition', case when s.id = 'demo' or s.id like 'demo-p%' then 'pro' else 'basics' end,
      'hours', s.demo_hours, 'trial_until', s.trial_until, 'paused', s.paused,
      'logins', (select string_agg(m.login_id, ', ') from public.members m where m.shop_id = s.id),
      'orders', (select count(*) from public.orders o where o.shop_id = s.id),
      'cfg', (select jsonb_build_object('storeName', c.data->'storeName', 'bank', c.data->'bank', 'holder', c.data->'holder',
                'account', c.data->'account', 'shipFee', c.data->'shipFee', 'template', c.data->'template', 'color', c.data->'color')
                from public.shop_config c where c.shop_id = s.id))
      order by (s.id in ('demo','basic')) desc, s.id), '[]'::json)
    from public.shops s where public._hub_demo_id(s.id));
end $$;

-- p_ids 여러 개를 한 번에 (예: 체험 계정 20개 전부). 정해진 칸만 바꿀 수 있어요
create or replace function public.hub_demo_cfg(p_ids text[], p_patch jsonb) returns json
language plpgsql security definer set search_path = public as $$
declare k text; v jsonb; clean jsonb := '{}'::jsonb; i text; n int := 0;
begin
  perform public._hub_guard();
  if p_ids is null or cardinality(p_ids) = 0 then raise exception '바꿀 체험상점을 골라 주세요'; end if;
  foreach i in array p_ids loop
    if not public._hub_demo_id(i) then raise exception '체험상점만 바꿀 수 있어요 (%)', i; end if;
  end loop;
  for k, v in select * from jsonb_each(coalesce(p_patch, '{}'::jsonb)) loop
    if k in ('storeName','bank','holder','account') then
      if jsonb_typeof(v) <> 'string' or length(v #>> '{}') > 40 or (v #>> '{}') ~ '[<>"`\\]' then raise exception '「%」 글자를 확인해 주세요 (40자까지)', k; end if;
      if k = 'storeName' and trim(v #>> '{}') = '' then raise exception '상점 이름을 넣어 주세요'; end if;
    elsif k = 'shipFee' then
      if jsonb_typeof(v) <> 'number' or (v::numeric) < 0 or (v::numeric) > 100000 then raise exception '택배비는 0~100,000원이에요'; end if;
    elsif k = 'template' then
      if jsonb_typeof(v) <> 'string' or length(v #>> '{}') > 2000 then raise exception '안내 문구는 2,000자까지예요'; end if;
    elsif k = 'color' then
      if jsonb_typeof(v) <> 'string' or (v #>> '{}') !~ '^[a-z]{2,12}$' then raise exception '색 이름을 확인해 주세요'; end if;
    else raise exception '「%」는 여기서 바꿀 수 없는 설정이에요', k; end if;
    clean := clean || jsonb_build_object(k, v);
  end loop;
  if clean = '{}'::jsonb then raise exception '바꿀 내용이 없어요'; end if;
  foreach i in array p_ids loop
    insert into public.shop_config(shop_id, data, updated_at) values (i, clean, (extract(epoch from clock_timestamp()) * 1000)::bigint)
      on conflict (shop_id) do update set data = public.shop_config.data || excluded.data, updated_at = excluded.updated_at;
    if clean ? 'storeName' then update public.shops set name = clean->>'storeName' where id = i; end if;
    n := n + 1;
  end loop;
  return json_build_object('changed', n);
end $$;

-- 12) 체험 계정 초기화 버튼 (예시 주문으로 새로 채우고 끝나는 날 비움)
create or replace function public.hub_demo_reset(p_id text) returns text
language plpgsql security definer set search_path = public as $$
begin
  perform public._hub_guard();
  if p_id !~ '^demo-[bp][0-9]{2}$' then raise exception '체험용 계정(basic01~·pro01~)만 초기화할 수 있어요'; end if;
  return public.demo_reset(p_id, p_id like 'demo-p%');
end $$;

revoke all on function public.hub_delete_shop(text,text), public._hub_demo_id(text), public.hub_demo_get(), public.hub_demo_cfg(text[],jsonb), public.hub_demo_reset(text) from public, anon;
grant execute on function public.hub_delete_shop(text,text), public.hub_demo_get(), public.hub_demo_cfg(text[],jsonb), public.hub_demo_reset(text) to authenticated;
grant execute on function public._hub_demo_id(text) to authenticated;

notify pgrst, 'reload schema';


-- ═══ 2026-12-24 추가: 업체용 홈 화면 위젯(갤럭시 오더혜 앱) — 위젯 연결 열쇠 ═══
-- (추가만. 다시 실행해도 안전) 열쇠 원문은 앱 위젯에만 저장, 서버엔 sha256 만 보관.
-- 열쇠로 볼 수 있는 것: 그 업체 현황판 건수·오늘 매출·업체 이름뿐 (이름·전화·주소 없음, 읽기 전용).
create table if not exists public.hub_widget_keys (
  shop_id text primary key references public.shops(id) on delete cascade,
  key_hash text not null unique,
  created_at timestamptz not null default now(),
  used_at timestamptz
);
alter table public.hub_widget_keys enable row level security;
revoke all on public.hub_widget_keys from public, anon, authenticated;
drop policy if exists hub_widget_keys_own on public.hub_widget_keys;
create policy hub_widget_keys_own on public.hub_widget_keys for select to authenticated using (shop_id = (select public.my_shop()));
grant select on public.hub_widget_keys to service_role;

-- 로그인한 업체가 새 열쇠 받기 (다시 받으면 예전 열쇠는 바로 못 씀)
create or replace function public.hub_widget_key() returns text
language plpgsql volatile security definer set search_path = public as $$
declare s text := public.my_shop(); k text;
begin
  if s is null then raise exception 'not_signed_in'; end if;
  k := 'ow' || replace(gen_random_uuid()::text, '-', '') || replace(gen_random_uuid()::text, '-', '');
  insert into public.hub_widget_keys (shop_id, key_hash) values (s, encode(sha256(convert_to(k, 'UTF8')), 'hex'))
    on conflict (shop_id) do update set key_hash = excluded.key_hash, created_at = now(), used_at = null;
  return k;
end $$;

-- 위젯 연결 끊기 (폰을 잃어버렸을 때 등)
create or replace function public.hub_widget_off() returns void
language sql volatile security definer set search_path = public as $$
  delete from public.hub_widget_keys where shop_id = public.my_shop();
$$;

-- 위젯 숫자 (edge function ohye-shop-widget 만 부름 — service_role)
create or replace function public.widget_by_key(p_key text) returns jsonb
language plpgsql volatile security definer set search_path = public as $$
declare s record;
begin
  if coalesce(p_key, '') !~ '^ow[0-9a-f]{64}$' then return null; end if;
  select w.shop_id, w.used_at, sh.name, sh.paused, sh.trial_until into s
    from public.hub_widget_keys w join public.shops sh on sh.id = w.shop_id
   where w.key_hash = encode(sha256(convert_to(p_key, 'UTF8')), 'hex');
  if not found then return null; end if;
  if s.paused or (s.trial_until is not null and s.trial_until < (now() at time zone 'Asia/Seoul')::date) then
    return jsonb_build_object('stopped', true, 'name', s.name, 'shop', s.shop_id);
  end if;
  if s.used_at is null or s.used_at < now() - interval '1 hour' then
    update public.hub_widget_keys set used_at = now() where shop_id = s.shop_id;
  end if;
  return public.widget_board_data(s.shop_id) || public.widget_today_sales(s.shop_id) || jsonb_build_object('name', s.name, 'shop', s.shop_id);   -- shop: 위젯이 누를 때 열 주소를 골라요 (hyemarket → 혜마켓 오더)
end $$;

revoke all on function public.hub_widget_key(), public.hub_widget_off(), public.widget_by_key(text) from public, anon;
revoke all on function public.widget_by_key(text) from authenticated;
grant execute on function public.hub_widget_key(), public.hub_widget_off() to authenticated;
grant execute on function public.widget_by_key(text) to service_role;
notify pgrst, 'reload schema';
