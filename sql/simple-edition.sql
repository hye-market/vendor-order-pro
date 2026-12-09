-- 오더 SIMPLE 판 추가 (2026-12-09, live-order 마이그레이션 simple_edition) — 추가만, 여러 번 실행해도 안전
-- SIMPLE = basics 와 같은 표·같은 데이터, 화면만 가벼운 판 (월 2,900원). SIMPLE ↔ basics ↔ PRO 는 판만 바꾸면 돼요.
-- 데모(홍보용) 업체 칸: 'simple' (아이디 simple = simple@liveorder.local, 비밀번호는 혜에게만 — 이 공개 저장소에 적지 않아요)
--   계정은 SQL Editor에서 따로 만들어요 (아래 맨 끝 주석 참고)

-- 1) 판 종류에 simple
alter table public.shops drop constraint if exists shops_edition_chk;
alter table public.shops add constraint shops_edition_chk check (edition is null or edition in ('basics','pro','simple'));

-- 2) 업체 추가·바꾸기에서 simple 허용
create or replace function public.hub_add_shop(p_id text, p_name text, p_login text, p_pin text, p_edition text, p_billing text default 'monthly')
 returns json language plpgsql security definer set search_path to 'public', 'extensions', 'auth'
as $function$
declare uid uuid; em text;
begin
  perform public._hub_guard();
  p_id := lower(trim(p_id)); p_login := lower(trim(coalesce(nullif(p_login, ''), p_id))); p_name := trim(p_name);
  if p_id !~ '^[a-z][a-z0-9-]{1,29}$' then raise exception '업체 코드는 영문 소문자로 시작, 소문자·숫자·- 2~30자예요'; end if;
  if p_id ~ '^demo' or p_id in ('basic','simple','hyemarket','hub','admin','app','tomato','jjinune','loveyourlook') then raise exception '「%」는 쓸 수 없는 업체 코드예요', p_id; end if;
  if p_login !~ '^[a-z][a-z0-9._-]{1,29}$' or p_login ~ '^(basic|pro)[0-9]{2}$' or p_login = 'simple' then raise exception '아이디는 영문 소문자로 시작, 2~30자예요'; end if;
  if p_name = '' or length(p_name) > 30 or p_name ~ '[<>"&`$\\]' then raise exception '업체 이름을 확인해 주세요 (30자까지, 특수문자 < > " & 제외)'; end if;
  if p_pin !~ '^[0-9]{4}$' then raise exception '비밀번호는 숫자 4자리예요'; end if;
  if p_edition not in ('basics','pro','simple') then raise exception 'simple·basics·pro 중 하나'; end if;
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
end $function$;

create or replace function public.hub_set_shop(p_id text, p_name text default null, p_edition text default null, p_billing text default null,
  p_paused boolean default null, p_note text default null, p_paid_until date default null)
 returns json language plpgsql security definer set search_path to 'public'
as $function$
begin
  perform public._hub_guard();
  if not exists (select 1 from public.shops where id = p_id and hub) then raise exception '업체를 찾을 수 없어요'; end if;
  if p_name is not null and (trim(p_name) = '' or length(p_name) > 30 or p_name ~ '[<>"&`$\\]') then raise exception '업체 이름을 확인해 주세요'; end if;
  if p_edition is not null and p_edition not in ('basics','pro','simple') then raise exception 'simple·basics·pro 중 하나'; end if;
  if p_billing is not null and p_billing not in ('monthly','free') then raise exception '월정액 또는 무료'; end if;
  update public.shops set
    name = coalesce(trim(p_name), name), edition = coalesce(p_edition, edition), billing = coalesce(p_billing, billing),
    paused = coalesce(p_paused, paused), note = case when p_note is null then note else nullif(trim(p_note), '') end,
    paid_until = coalesce(p_paid_until, paid_until)
   where id = p_id;
  return (select row_to_json(s) from public.shops s where id = p_id);
end $function$;

-- 3) 이번 달 받을 이용료: SIMPLE 2,900 · basics 4,900 · PRO 9,900
create or replace function public.hub_usage()
 returns json language plpgsql stable security definer set search_path to 'public'
as $function$
begin
  perform public._hub_guard();
  return json_build_object(
    'db_bytes', pg_database_size(current_database()),
    'limit_bytes', 500 * 1024 * 1024,
    'orders_all', (select count(*) from public.orders),
    'orders_hub', (select count(*) from public.orders o join public.shops s on s.id = o.shop_id and s.hub and s.id !~ '^demo-'),
    'shops_hub', (select count(*) from public.shops where hub and id !~ '^demo-'),
    'shops_paused', (select count(*) from public.shops where hub and paused and id !~ '^demo-'),
    'monthly_due', (select coalesce(sum(case edition when 'pro' then 9900 when 'simple' then 2900 else 4900 end), 0)
                      from public.shops where hub and not paused and billing = 'monthly' and id !~ '^demo-'),
    'last_backup', (select max(created_at) from storage.objects where bucket_id = 'hub-backups'));
end $function$;

-- 4) 데모 SIMPLE 업체 칸 ('simple') — 관리자 「체험상점」·「데모용」 칸에도 보이게
create or replace function public._hub_demo_id(p_id text) returns boolean language sql immutable set search_path to 'public'
as $function$ select p_id in ('demo','basic','simple') or p_id ~ '^demo-[bp][0-9]{2}$' $function$;

create or replace function public.hub_demo_get()
 returns json language plpgsql stable security definer set search_path to 'public'
as $function$
begin
  perform public._hub_guard();
  return (select coalesce(json_agg(json_build_object(
      'id', s.id, 'name', s.name, 'kind', case when s.id in ('demo','basic','simple') then 'demo' else 'trial' end,
      'edition', case when s.id = 'demo' or s.id like 'demo-p%' then 'pro' when s.id = 'simple' then 'simple' else 'basics' end,
      'hours', s.demo_hours, 'trial_until', s.trial_until, 'paused', s.paused,
      'logins', (select string_agg(m.login_id, ', ') from public.members m where m.shop_id = s.id),
      'orders', (select count(*) from public.orders o where o.shop_id = s.id),
      'cfg', (select jsonb_build_object('storeName', c.data->'storeName', 'bank', c.data->'bank', 'holder', c.data->'holder',
                'account', c.data->'account', 'shipFee', c.data->'shipFee', 'template', c.data->'template', 'color', c.data->'color')
                from public.shop_config c where c.shop_id = s.id))
      order by (s.id in ('demo','basic','simple')) desc, s.id), '[]'::json)
    from public.shops s where public._hub_demo_id(s.id));
end $function$;

insert into public.shops(id, name, demo_hours) values ('simple', '체험상점', 24) on conflict (id) do nothing;

-- 예시 데이터: basics 데모(basic)의 주문·고객·메모·설정을 한 번만 복사 (이미 주문이 있으면 건너뜀)
do $$
begin
  if not exists (select 1 from public.orders where shop_id = 'simple') then
    insert into public.orders(shop_id, date, customer_name, product_number, size, quantity, unit_price, is_paid, is_card, created_at)
      select 'simple', date, customer_name, product_number, size, quantity, unit_price, is_paid, is_card, created_at from public.orders where shop_id = 'basic';
    insert into public.customers(shop_id, name, phone, address, memo, updated_at)
      select 'simple', name, phone, address, memo, updated_at from public.customers where shop_id = 'basic' on conflict do nothing;
    insert into public.memos(shop_id, date, text, updated_at)
      select 'simple', date, text, updated_at from public.memos where shop_id = 'basic' on conflict do nothing;
    insert into public.shop_config(shop_id, data, updated_at)
      select 'simple', coalesce(data, '{}'::jsonb) || jsonb_build_object('storeName','체험상점','bank','체험은행','holder','체험상점','account','123-456-789012','usdOn',false),
             (extract(epoch from now()) * 1000)::bigint from public.shop_config where shop_id = 'basic'
      on conflict (shop_id) do nothing;
  end if;
end $$;

-- 데모 계정 만들기 (한 번, SQL Editor에서 — 비밀번호 4자리는 혜가 정해서 넣어요. 앱은 내부에서 lo-<4자리>-pin 으로 보내요)
--   아래 select 를 쓰지 않고, demo_account 와 같은 방식(auth.users + auth.identities + members(owner, login_id 'simple'))으로 만들었어요.

-- ===== SIMPLE 체험용 계정 simple01~10 (2026-12-09, live-order 마이그레이션 simple_trials) =====
-- 체험 계정 규칙에 SIMPLE 추가: 아이디 simple01~ · 서버 업체 demo-s01~ (basics 예시 데이터)
create or replace function public._hub_demo_id(p_id text) returns boolean language sql immutable set search_path to 'public'
as $function$ select p_id in ('demo','basic','simple') or p_id ~ '^demo-[bps][0-9]{2}$' $function$;
-- 함수 안의 체험 계정 모양 '^demo-[bp]…' → '^demo-[bps]…', '(basic|pro)[0-9]{2}' → '(basic|pro|simple)[0-9]{2}' 로 바꾼 것:
--   hub_me · demo_account · demo_reset · hub_demo_reset · hub_demo_cycle · hub_set_trial · hub_add_shop · hub_demo_get(edition simple)
--   (마이그레이션 simple_trials 가 지금 함수 본문에서 글자만 바꿔 다시 만들어요)
-- demo-s01~10 은 hub=true · edition='simple' · billing='free'
