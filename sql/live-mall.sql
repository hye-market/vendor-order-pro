-- 🛍 미니몰(라이브 주문 페이지, hye-market/live) — live-order 서버에 2026-12-09 적용됨 (마이그레이션 live_addr_purge_and_sync_customers)
-- 1) live_sync_order_app(p_room): 미니몰 주문 → 오더혜 주문(orders) + 손님 연락처·주소 → 오더혜 고객 정보(customers, 이름 기준)
-- 2) live_purge_addr(): 오더혜로 가져온 주문은 48시간 뒤, 안 가져온 주문은 7일 뒤 주소를 지움(전화번호는 주문 조회용으로 남김).
--    live_customers(재주문 자동 채우기) 주소도 48시간 뒤 지움. pg_cron 'live-addr-purge' 매시 7분.
-- 원본은 Supabase 마이그레이션 기록에 있어요: select * from supabase_migrations.schema_migrations where name like 'live_addr%';
select cron.schedule('live-addr-purge', '7 * * * *', 'select public.live_purge_addr()');
