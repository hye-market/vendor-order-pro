-- 🔢 수량 단위(개·장·세트) 칸 추가 (2026-12-24, 혜 요청) — 여러 번 돌려도 괜찮아요
-- 추가만 해요: 지금 주문·금액·고객은 하나도 안 바뀌고, 예전 주문은 단위가 비어 있어요.
-- 돌리는 곳: live-order(혜마켓 오더 + 오더혜 업체 전부 + 데모) 한 번 · 기존 3업체는 업체 서버마다 한 번
alter table public.orders add column if not exists unit text not null default '';
alter table public.trash  add column if not exists unit text not null default '';
notify pgrst, 'reload schema';
