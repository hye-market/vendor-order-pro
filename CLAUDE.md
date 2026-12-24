# 작업 규칙 (모든 Claude 세션 필수)

이 저장소는 **실제 업체들이 라방 중에 쓰는 앱**이에요. 아래 규칙을 꼭 지켜요.

1. 업체 앱(`app/`)은 **`release/` 만** 불러와요. `template/`·`template-basics/` 를 고쳐도 업체에는 안 나가요.
2. 업체에 내보내려면 반드시 `python3 scripts/release.py --assets <npm 자료> [--chrome <크롬>]` → 시험(앱·basics·SIMPLE·ZERO·PRO) 통과 → 커밋·푸시.
   **`release/` 파일을 손으로 고치거나 복사하지 않아요.** 시험이 실패하면 출시하지 않아요.
3. 문제가 생기면 즉시 `python3 scripts/release.py --rollback` → 커밋·푸시 (바로 전 출시본으로).
3-1. `app/loader.js`·`app/*.html` 은 release 단계 없이 바로 나가요(두 주소 모두) → 고치면 반드시 `scripts/smoke_test_app.py` 통과 후 푸시.
   신규 업체 주소 orderhye.github.io 는 입구만 있음 (`scripts/build_orderhye.py` 로 생성, 화면·업체 목록은 이 저장소).
4. **새 업체(셀러헬퍼식, 기본)**: live-order 한 서버에 업체별 칸. 등록·PRO 전환·정지·비밀번호는 혜 관리자 화면(`app/admin.html`) = SQL 함수 `hub_add_shop`·`hub_set_shop`·`hub_set_pin` (sql/hub-setup.sql). 업체는 `orderhye.github.io/app/` 에서 아이디로 로그인 (loader.js HUB).
   live-order에 업체 칸(shop_id)이 있는 **새 표를 만들면 반드시 RLS + `(select my_shop())` 규칙** → `hub_audit()` 이 ok 여야 해요. 실제 계정 섞임 시험은 README 「셀러헬퍼식」 참고.
   기존 업체(업체마다 서버)의 등록·PRO 전환·정지·무료/월정액은 `scripts/add_shop.py` 로만 (`app/s/*.json`). 공개 키(sb_publishable_)만 넣어요.
5. 새 업체는 live-order 한 서버(셀러헬퍼식), 기존 3업체는 업체마다 따로(C안). 스키마는 **추가만** (칸 지우기·이름 바꾸기 금지) — 업체별 서버는 `sql/new-shop-setup-pro.sql`, live-order 업체 관리는 `sql/hub-setup.sql` 기준.
   live-order 매일 백업(edge function `hub-backup`, 원본 `supabase/functions/hub-backup/`)이 새 표도 담도록 표 목록을 함께 고쳐요.
5-1. 브랜드는 오더혜: 로고·by 오더혜·문의(https://pf.kakao.com/_xnwteX)는 `scripts/brand_ohye.py`가 틀마다 입혀요 (빌드 스크립트가 자동 호출). 「혜랑이」·예전 오픈카톡 주소를 새로 넣지 않아요.
6. 작업할 때마다 앱 안 사용법(PRO `build_template.py` · basics `build_basics.py` · SIMPLE `build_simple.py` · ZERO `build_zero.py` — basics 틀을 다시 뽑으면 SIMPLE → ZERO 순서로 다시)과 `README.md` 운영 사용법을 함께 고쳐요.
   업그레이드마다 공지: 혜 관리 화면(`app/admin.html`)은 `ADMIN_NEWS` 맨 앞 한 줄 + `ADMIN_NEWS_ID`·`ADMIN_NEWS_AT`(출시 시각, 24시간 표시)·`VERSION`, 업체 앱은 `scripts/news.py` NEWS 한 줄 + NEWS_ID.
6-1. 버전 앞자리: 혜마켓 오더 2.x · 오더혜 ZERO·SIMPLE·BASIC·PRO·3업체 1.x · 송금링크 0.x. 올릴 때는 뒷자리만 (README 「버전 번호 규칙」).
7. 혜(운영자)는 개발자가 아니에요. 설명은 쉬운 한국어로, 결과는 "업체 화면이 어떻게 바뀌는지" 기준으로.

npm 자료 만들기: `npm pack @supabase/supabase-js@2.119.2 xlsx@0.18.5 pretendard@1.3.9` 후 각각 `<이름>/package/` 로 풀기
(폴더 이름: `supabase-supabase-js-2.119.2`, `xlsx-0.18.5`, `pretendard`)
