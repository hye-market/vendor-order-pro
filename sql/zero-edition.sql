-- 오더 ZERO 판을 서버에 (live-order, 2026-12-24 혜 요청 「심플버젼처럼 제로버젼을 따로 만들어줘」)
--   1) 판 zero 허용 · 업체 등록/판 바꾸기 · 체험 계정 zero01~(업체 칸 demo-z01~)  2) 데모 전용 칸 zero (SIMPLE 데모와 주문이 섞이지 않게)
--   추가만 해요. 여러 번 돌려도 괜찮아요. 요금 월 1,900원 (혜 결정).
alter table public.shops drop constraint if exists shops_edition_chk;
alter table public.shops add constraint shops_edition_chk check (edition is null or edition in ('basics','pro','simple','zero'));

-- 지금 함수 본문에서 글자만 바꿔 다시 만들어요 (권한은 그대로). 바꿀 자리가 없으면 멈춰요
do $$
declare r record; d text; o text;
begin
  for r in select * from (values
    ('hub_me', '[bps]', '[bpsz]'), ('hub_demo_reset', '[bps]', '[bpsz]'), ('hub_demo_cycle', '[bps]', '[bpsz]'), ('hub_set_trial', '[bps]', '[bpsz]'),
    ('_hub_demo_id', '[bps]', '[bpsz]'), ('_hub_demo_id', $q$'basic','simple')$q$, $q$'basic','simple','zero')$q$),
    ('demo_reset', '[bps]', '[bpsz]'),
    ('demo_reset', $q$  return p_shop || ' 초기화 완료';$q$, $q$  if p_shop like 'demo-z%' then   -- ZERO: 상품·사이즈만 없는 예시 주문 (고객명은 그대로)
    update orders set product_number = '', size = '' where shop_id = p_shop;
    delete from product_costs where shop_id = p_shop;
  end if;
  return p_shop || ' 초기화 완료';$q$),
    ('demo_account', '(basic|pro|simple)', '(basic|pro|simple|zero)'),
    ('hub_add_shop', '(basic|pro|simple)', '(basic|pro|simple|zero)'), ('hub_add_shop', $q$p_login = 'simple'$q$, $q$p_login in ('simple','zero')$q$),
    ('hub_add_shop', $q$('basic','simple','hyemarket'$q$, $q$('basic','simple','zero','hyemarket'$q$),
    ('hub_add_shop', $q$('basics','pro','simple')$q$, $q$('basics','pro','simple','zero')$q$), ('hub_add_shop', 'simple·basics·pro 중 하나', 'zero·simple·basics·pro 중 하나'),
    ('hub_set_shop', $q$('basics','pro','simple')$q$, $q$('basics','pro','simple','zero')$q$), ('hub_set_shop', 'simple·basics·pro 중 하나', 'zero·simple·basics·pro 중 하나'),
    ('hub_usage', $q$when 'simple' then 2900$q$, $q$when 'simple' then 2900 when 'zero' then 1900$q$),
    ('hub_demo_get', $q$('demo','basic','simple')$q$, $q$('demo','basic','simple','zero')$q$),
    ('hub_demo_get', $q$when s.id = 'simple'$q$, $q$when s.id = 'zero' or s.id like 'demo-z%' then 'zero' when s.id = 'simple'$q$)
  ) as t(fn, a, b) loop
    select pg_get_functiondef(p.oid) into strict d from pg_proc p join pg_namespace n on n.oid = p.pronamespace where n.nspname = 'public' and p.proname = r.fn;
    if position(r.b in d) > 0 then continue; end if;   -- 이미 바꿈
    o := replace(d, r.a, r.b);
    if o = d then raise exception '% 에서 바꿀 자리를 못 찾았어요: %', r.fn, r.a; end if;
    execute o;
  end loop;
end $$;

-- ===== 데모 전용 칸 =====
insert into public.shops(id, name, demo_hours) values ('zero', '체험상점', 1) on conflict (id) do nothing;

-- 예시 주문: basics 데모(basic)에서 상품·사이즈만 빼고
do $$
begin
  if not exists (select 1 from public.orders where shop_id = 'zero') then
    insert into public.orders(shop_id, date, customer_name, product_number, size, quantity, unit_price, is_paid, is_card, created_at)
      select 'zero', date, customer_name, '', '', quantity, unit_price, is_paid, is_card, created_at from public.orders where shop_id = 'basic';
    insert into public.customers(shop_id, name, phone, address, memo, updated_at) select 'zero', name, phone, address, memo, updated_at from public.customers where shop_id = 'basic' on conflict do nothing;
  end if;
end $$;
insert into public.shop_config(shop_id, data, updated_at)
  values ('zero', '{"storeName":"체험상점","color":"green","usdOn":false,"bank":"체험은행","holder":"체험상점","account":"123-456-789012"}'::jsonb, (extract(epoch from now()) * 1000)::bigint) on conflict (shop_id) do nothing;

-- 데모 아이디 zero (비밀번호 = app/s/demo-zero.json 의 open.pw — <PW> 자리에 넣어요)
do $$
declare uid uuid; em text := 'zero@liveorder.local';
begin
  if exists (select 1 from auth.users where email = em) then return; end if;
  uid := gen_random_uuid();
  insert into auth.users(instance_id, id, aud, role, email, encrypted_password, email_confirmed_at,
                         raw_app_meta_data, raw_user_meta_data, created_at, updated_at,
                         confirmation_token, email_change, email_change_token_new, recovery_token)
  values ('00000000-0000-0000-0000-000000000000', uid, 'authenticated', 'authenticated', em,
          extensions.crypt('<PW>', extensions.gen_salt('bf')), now(),
          '{"provider":"email","providers":["email"]}', '{}', now(), now(), '', '', '', '');
  insert into auth.identities(provider_id, user_id, identity_data, provider, last_sign_in_at, created_at, updated_at)
  values (uid::text, uid, jsonb_build_object('sub', uid::text, 'email', em, 'email_verified', true), 'email', now(), now(), now());
  insert into public.members(user_id, shop_id, role, login_id) values (uid, 'zero', 'owner', 'zero');
end $$;

-- ===== 체험용 계정 zero01~zero10 (비밀번호 4자리는 공개 저장소에 적지 않아요) =====
--   select public.demo_account('zero01', '<4자리>', 'demo-z01', false);  … zero10 까지
--   update public.shops set hub = true, edition = 'zero', billing = 'free' where id ~ '^demo-z[0-9]{2}$';
