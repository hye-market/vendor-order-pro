-- 오더혜 데모(홍보용) 24시간 제한 — live-order 서버 (추가만, 다시 실행해도 안전)
--
-- 데모(홍보용)  = 누구나 같은 아이디로 들어오는 체험상점 `demo`(PRO) · `basic`(basics)
--                → 기기마다 처음 들어온 때부터 24시간 뒤 서버가 데이터를 내주지 않아요.
--                  로그아웃했다 다시 로그인해도, 같은 폰·컴퓨터에서 시크릿 창으로 들어와도 시간은 처음부터 이어져요.
-- 체험용(지정)  = 앱주문관리에서 고객 한 명에게 배정하는 basic01~10 · pro01~10 (demo-b01~ · demo-p01~)
--                → 24시간 제한 없음 (기간은 앱주문관리 14일 체험으로 관리)
-- 실제 업체·혜마켓 = 제한 없음 (demo_hours 가 비어 있음)

-- 1) 업체마다 데모 제한 시간 (비어 있으면 제한 없음)
alter table public.shops add column if not exists demo_hours integer;
update public.shops set demo_hours = 24 where id in ('demo', 'basic') and demo_hours is null;

-- 2) 데모에 들어온 기기 기록 (서버만 읽고 씀 — 앱에서는 못 봐요)
create table if not exists public.demo_devices (
  shop_id text not null references public.shops(id) on delete cascade,
  device text not null,                         -- 기기마다 만든 무작위 번호 (앱이 요청에 같이 보냄)
  fp text not null default '',                  -- 같은 기기 묶음 (연결 주소 + 브라우저 종류) — 시크릿 창으로 새로 시작 못 하게
  first_at timestamptz not null default now(),  -- 이 기기의 24시간 시작
  last_at timestamptz not null default now(),
  primary key (shop_id, device));
create index if not exists demo_devices_fp on public.demo_devices (shop_id, fp);
alter table public.demo_devices enable row level security;
revoke all on public.demo_devices from anon, authenticated;

-- 요청에 같이 온 기기 번호 / 기기 묶음
create or replace function public._demo_dev() returns text
language sql stable set search_path = public as $$
  select case when d ~ '^[A-Za-z0-9-]{16,64}$' then d end
    from (select current_setting('request.headers', true)::json ->> 'x-ohye-device' as d) x
$$;
create or replace function public._demo_fp() returns text
language sql stable set search_path = public, extensions as $$
  select md5(coalesce(h ->> 'cf-connecting-ip', split_part(coalesce(h ->> 'x-forwarded-for', ''), ',', 1), '') || '|' || coalesce(h ->> 'user-agent', ''))
    from (select current_setting('request.headers', true)::json as h) x
$$;

-- 3) 내 업체: 정지된 업체 ✕ · 데모는 이 기기의 24시간 안에서만 (화면을 우회해도 서버가 막아요)
create or replace function public.my_shop() returns text
language sql stable security definer set search_path to 'public' as $$
  select m.shop_id from public.members m join public.shops s on s.id = m.shop_id
   where m.user_id = auth.uid()
     and not s.paused
     and (s.demo_hours is null
          or exists (select 1 from public.demo_devices d
                      where d.shop_id = s.id and d.device = public._demo_dev()
                        and d.first_at > now() - make_interval(hours => s.demo_hours)))
$$;

-- 4) 데모 들어오기: 앱이 로그인 직후·켤 때마다 불러요 → 이 기기의 남은 시간
create or replace function public.demo_enter() returns json
language plpgsql volatile security definer set search_path = public as $$
declare sid text; hrs int; dev text := public._demo_dev(); f text := public._demo_fp(); st timestamptz; ends timestamptz;
begin
  select s.id, s.demo_hours into sid, hrs from public.members m join public.shops s on s.id = m.shop_id
   where m.user_id = auth.uid() and not s.paused;
  if sid is null then return json_build_object('demo', false, 'ok', false); end if;
  if hrs is null then return json_build_object('demo', false, 'ok', true); end if;
  if dev is null then return json_build_object('demo', true, 'ok', false, 'reason', 'device'); end if;
  select first_at into st from public.demo_devices where shop_id = sid and device = dev;
  if st is null then
    -- 같은 기기 묶음(시크릿 창·다시 설치)이 먼저 들어왔으면 그 시간을 이어받아요
    select min(first_at) into st from public.demo_devices where shop_id = sid and fp = f and f <> '';
    st := coalesce(st, now());
    insert into public.demo_devices(shop_id, device, fp, first_at, last_at) values (sid, dev, f, st, now())
      on conflict (shop_id, device) do nothing;
  else
    update public.demo_devices set last_at = now() where shop_id = sid and device = dev;
  end if;
  ends := st + make_interval(hours => hrs);
  return json_build_object('demo', true, 'ok', ends > now(), 'hours', hrs, 'started_at', st, 'ends_at', ends,
                           'left_min', greatest(0, floor(extract(epoch from (ends - now())) / 60))::int);
end $$;

-- 5) 관리자(혜): 데모 현황 · 시간 바꾸기 · 기록 지우기
create or replace function public.hub_demo_stats() returns json
language plpgsql stable security definer set search_path = public as $$
begin
  perform public._hub_guard();
  return (select coalesce(json_agg(json_build_object(
      'id', s.id, 'name', s.name, 'hours', s.demo_hours,
      'devices', (select count(*) from public.demo_devices d where d.shop_id = s.id),
      'active', (select count(*) from public.demo_devices d where d.shop_id = s.id and d.first_at > now() - make_interval(hours => s.demo_hours)),
      'today', (select count(*) from public.demo_devices d where d.shop_id = s.id and d.first_at > now() - interval '1 day'),
      'last_at', (select max(d.last_at) from public.demo_devices d where d.shop_id = s.id)) order by s.id), '[]'::json)
    from public.shops s where s.demo_hours is not null or s.id in ('demo', 'basic'));
end $$;
create or replace function public.hub_demo_set(p_id text, p_hours int default null, p_clear boolean default false) returns json
language plpgsql security definer set search_path = public as $$
begin
  perform public._hub_guard();
  if p_id not in ('demo', 'basic') then raise exception '데모(홍보용) 체험상점만 바꿀 수 있어요'; end if;
  if p_hours is not null and (p_hours < 1 or p_hours > 720) then raise exception '시간은 1~720시간이에요'; end if;
  if p_hours is not null then update public.shops set demo_hours = p_hours where id = p_id; end if;
  if p_clear then delete from public.demo_devices where shop_id = p_id; end if;
  return public.hub_demo_stats();
end $$;

revoke all on function public._demo_dev(), public._demo_fp(), public.demo_enter(), public.hub_demo_stats(), public.hub_demo_set(text,int,boolean) from public, anon;
grant execute on function public._demo_dev(), public._demo_fp() to authenticated;
grant execute on function public.demo_enter(), public.hub_demo_stats(), public.hub_demo_set(text,int,boolean) to authenticated;


-- ═══ 2026-12-05 추가: 체험용 기간 · 혜 기기 제한 없음 ═══

-- 6) 체험용(지정 계정) 끝나는 날 — 혜가 관리자 화면에서 정해요 (비어 있으면 기간 제한 없음)
alter table public.shops add column if not exists trial_until date;

-- 7) 혜(관리자) 기기 — 데모를 시간 제한 없이 (관리자 화면 「이 기기 제한 없이」)
create table if not exists public.demo_exempt (
  device text primary key, label text not null default '', created_at timestamptz not null default now());
alter table public.demo_exempt enable row level security;
revoke all on public.demo_exempt from anon, authenticated;

-- 8) 내 업체: 정지 ✕ · 체험용은 끝나는 날까지 (한국 날짜) · 데모는 이 기기 24시간 안 또는 혜 기기
create or replace function public.my_shop() returns text
language sql stable security definer set search_path to 'public' as $$
  select m.shop_id from public.members m join public.shops s on s.id = m.shop_id
   where m.user_id = auth.uid()
     and not s.paused
     and (s.trial_until is null or s.trial_until >= (now() at time zone 'Asia/Seoul')::date)
     and (s.demo_hours is null
          or exists (select 1 from public.demo_exempt e where e.device = public._demo_dev())
          or exists (select 1 from public.demo_devices d
                      where d.shop_id = s.id and d.device = public._demo_dev()
                        and d.first_at > now() - make_interval(hours => s.demo_hours)))
$$;

create or replace function public.demo_enter() returns json
language plpgsql volatile security definer set search_path = public as $$
declare sid text; hrs int; dev text := public._demo_dev(); f text := public._demo_fp(); st timestamptz; ends timestamptz;
begin
  select s.id, s.demo_hours into sid, hrs from public.members m join public.shops s on s.id = m.shop_id
   where m.user_id = auth.uid() and not s.paused;
  if sid is null then return json_build_object('demo', false, 'ok', false); end if;
  if hrs is null then return json_build_object('demo', false, 'ok', true); end if;
  if dev is null then return json_build_object('demo', true, 'ok', false, 'reason', 'device'); end if;
  if exists (select 1 from public.demo_exempt where device = dev) then
    return json_build_object('demo', true, 'ok', true, 'exempt', true, 'hours', hrs);
  end if;
  select first_at into st from public.demo_devices where shop_id = sid and device = dev;
  if st is null then
    select min(first_at) into st from public.demo_devices where shop_id = sid and fp = f and f <> '';
    st := coalesce(st, now());
    insert into public.demo_devices(shop_id, device, fp, first_at, last_at) values (sid, dev, f, st, now())
      on conflict (shop_id, device) do nothing;
  else
    update public.demo_devices set last_at = now() where shop_id = sid and device = dev;
  end if;
  ends := st + make_interval(hours => hrs);
  return json_build_object('demo', true, 'ok', ends > now(), 'hours', hrs, 'started_at', st, 'ends_at', ends,
                           'left_min', greatest(0, floor(extract(epoch from (ends - now())) / 60))::int);
end $$;

-- 앱 입구가 쓰는 내 업체 정보 + 체험 끝나는 날
create or replace function public.hub_me() returns json
language sql stable security definer set search_path = public as $$
  select json_build_object(
    'shop', m.shop_id, 'name', s.name, 'edition', s.edition, 'hub', coalesce(s.hub, false),
    'paused', coalesce(s.paused, false), 'admin', public.is_hub_admin(),
    'trial', m.shop_id ~ '^demo-[bp][0-9]{2}$', 'trial_until', s.trial_until,
    'trial_over', coalesce(s.trial_until < (now() at time zone 'Asia/Seoul')::date, false))
  from public.members m left join public.shops s on s.id = m.shop_id
  where m.user_id = auth.uid()
$$;

create or replace function public.hub_shops() returns json
language plpgsql stable security definer set search_path = public, auth as $$
declare r json; now_ms bigint := (extract(epoch from now()) * 1000)::bigint;
begin
  perform public._hub_guard();
  select coalesce(json_agg(x order by x.demo, x.created_at desc), '[]'::json) into r from (
    select s.id, s.name, s.edition, s.billing, s.paused, s.note, s.paid_until, s.created_at, s.trial_until,
           (s.id ~ '^demo-') as demo,
           (select string_agg(m.login_id, ', ') from public.members m where m.shop_id = s.id) as logins,
           (select max(u.last_sign_in_at) from public.members m join auth.users u on u.id = m.user_id where m.shop_id = s.id) as last_login,
           (select count(*) from public.orders o where o.shop_id = s.id) as orders,
           (select count(*) from public.orders o where o.shop_id = s.id and o.created_at > now_ms - 30::bigint*86400000) as orders_30d,
           (select max(o.created_at) from public.orders o where o.shop_id = s.id) as last_order_ms
      from public.shops s where s.hub) x;
  return r;
end $$;

-- 관리자: 체험용 끝나는 날 정하기 (null = 기간 없음)
create or replace function public.hub_set_trial(p_id text, p_until date) returns json
language plpgsql security definer set search_path = public as $$
begin
  perform public._hub_guard();
  if p_id !~ '^demo-[bp][0-9]{2}$' then raise exception '체험용 계정(basic01~·pro01~)만 기간을 정할 수 있어요'; end if;
  if p_until is not null and p_until > (now() at time zone 'Asia/Seoul')::date + 365 then raise exception '1년 안의 날짜로 정해 주세요'; end if;
  update public.shops set trial_until = p_until where id = p_id;
  return json_build_object('id', p_id, 'trial_until', p_until);
end $$;

-- 관리자: 혜 기기 데모 제한 없음 켜기/끄기 + 목록
create or replace function public.hub_demo_exempt(p_device text default null, p_label text default null, p_on boolean default null) returns json
language plpgsql security definer set search_path = public as $$
begin
  perform public._hub_guard();
  if p_device is not null then
    if p_device !~ '^[A-Za-z0-9-]{16,64}$' then raise exception '기기 번호 모양이 맞지 않아요'; end if;
    if p_on then insert into public.demo_exempt(device, label) values (p_device, left(coalesce(p_label, ''), 60))
                 on conflict (device) do update set label = excluded.label;
    elsif p_on is false then delete from public.demo_exempt where device = p_device; end if;
  end if;
  return (select coalesce(json_agg(json_build_object('device', device, 'label', label, 'created_at', created_at) order by created_at), '[]'::json) from public.demo_exempt);
end $$;

revoke all on function public.hub_set_trial(text, date), public.hub_demo_exempt(text, text, boolean) from public, anon;
grant execute on function public.hub_set_trial(text, date), public.hub_demo_exempt(text, text, boolean) to authenticated;

notify pgrst, 'reload schema';
