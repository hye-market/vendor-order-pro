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

notify pgrst, 'reload schema';
