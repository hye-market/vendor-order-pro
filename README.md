# 타업체 오더 틀 (PRO · basics)

- 판매 안내 페이지: https://hye-market.github.io/vendor-order-pro/sales/ (basics 무료 · PRO 「문의」, 두 체험상점 링크, 오픈카톡 문의)
- **PRO** = `template/` (가계부 포함) · **basics** = `template-basics/` (무료판, 「혜랑이 문의」·「PRO 업그레이드」 안내 포함)
- 두 판 모두 **같은 설치 SQL** `sql/new-shop-setup-pro.sql` → basics에서 PRO로 바꿀 때는 파일만 바꾸면 돼요 (데이터·로그인 그대로)

혜마켓 **오더 PRO**(`hye-market/order`)를 바탕으로 만든, 다른 업체용 오더 앱의 기본 틀입니다.
업체마다 이 틀에 **업체명·Supabase 주소·공개 키**만 넣어서 씁니다. (화면 코드는 하나, 데이터베이스는 업체별로 따로)

- 기준 소스: `hye-market/order` 커밋 `080696d` (📦 보관 출고·「안내 복사」 글자 버튼·새 버전 알림·안내 문구 설정/미리보기 포함)
- **정식 판매본 PRO 1.1** — 체험 계정·예시 데이터·혜마켓 서버 정보 없이, 업체명·서버만 넣어 바로 배포 (틀에 `체험`·`demo-vendor` 글자가 있으면 `build_template.py`가 멈춤)
- 앱 이름: `「업체명」 오더 PRO`, 하단 서명 `by 혜랑이`

## 오더 PRO에서 바꾼 것

| 구분 | 내용 |
|---|---|
| 뺀 기능 | 공구 고객 (칸·버튼·필터·고객 창 체크·출고 알림·사용법·⚙ 설정 「공구 문구」 탭) — 코드 안 `FEAT_GROUP = false` |
| 판매본 표시 | 화면 맨 아래 `오더 PRO 1.1 · 빌드번호`, 사용법 「혜랑이 문의」에 버전 번호 안내. 빌드번호는 틀을 만들 때마다 새로 찍혀서 업체 화면에 「새 버전이 나왔어요 · 새로고침」 알림이 떠요 |
| 끊은 연동 | 혜마켓 가계부·세무로 보내던 자동 전송 (업체 매출이 혜마켓 장부로 가지 않게) |
| 가계부 | 업체 전용 `ledger.html` — 상단 「가계부」 버튼으로 새 창, **오더 로그인 그대로(따로 로그인 없음)**. 업체 서버에 저장, 오더 입금·카드 주문이 바로 매출로(동기화 없음), 하루 정리로 지운 주문도 보관분으로 남음. 판매허브 가계부(hyemarket-tax ledger) 화면을 옮김: 월간 대시보드·입력·고정비·연간·항목 설정·사용법·CSV |
| 택배 | 택배센터는 오더 안에서 바로 열림 (로그인 없음) |
| 보안 | CSP·SRI(외부 파일 3개 고정)·클릭재킹 차단·referrer 숨김, 로그인 5번 틀리면 잠금, 4자리 PIN 지원(`lo-<PIN>-pin`), 🔑 비밀번호 변경·8자 안내 띠 |
| 그대로 | 자동 로그아웃 **없음**, 택배센터(LoIS 엑셀·송장·주소록), 킵 기한, 거파·주의 고객, 할인/쿠폰, 택배비 자동, 출고 방법(택배·위탁·바로출고), 판매채널, TOP 10 |
| 문의 | 상단 노란 「혜랑이 문의」 → 오픈카톡 https://open.kakao.com/o/sGXX5AWi (모든 업체 공통, 업체가 못 바꿈) |
| 문구 | 혜마켓·러버블 문구 → 업체명/「예전 프로그램」, 개인정보 링크는 업체 자기 `privacy.html` |

## 파일

```
template/index.html      틀 (자리표시 __SHOP_NAME__ · __SUPABASE_REF__ · __SUPABASE_KEY__)
template/ledger.html     가계부 틀 (오더와 같은 로그인 보관 이름 __AUTH_KEY__)
template/privacy.html    업체 개인정보 처리 안내 틀
sql/ledger-addon.sql     가계부 서버 준비 (설치·업그레이드 SQL에도 들어 있음)
sql/new-shop-setup-pro.sql  새 업체 DB 설치 (테이블 11 · 정책 14 · 함수 7 · 실시간)
sql/upgrade-to-pro.sql      기존 업체 DB(토마토·찌누네·러브유어룩) → PRO 구조로 (데이터 유지, 여러 번 실행해도 안전)
scripts/build_template.py   오더 PRO index.html → 틀 다시 만들기 (PRO가 바뀌면 이걸로 다시 뽑음)
scripts/build_ledger.py     판매허브 가계부 → 업체 가계부 틀
scripts/make_shop.py        틀 → 업체 폴더 (index.html + ledger.html + privacy.html + .github/workflows/keepalive.yml)
scripts/smoke_test.py       가짜 서버로 화면 시험 (70개 항목, 가계부·태블릿 폭·보관·버전·설정 공구 탭 포함)
```

## 새 업체 만들기

1. 업체 이메일 Supabase 계정 → 서울 프로젝트 → **Authentication → Users → Add user** (사장 계정, 4자리면 `lo-1234-pin`)
2. SQL Editor에 `sql/new-shop-setup-pro.sql` 붙여넣고 `SHOP_ID`·`SHOP_NAME`·`OWNER_EMAIL`만 바꿔 Run
3. PRO: `python3 scripts/make_shop.py 업체명 <프로젝트ref> <sb_publishable_키> out/<업체ID>`
   basics: 같은 명령 끝에 `--basics` (index.html·privacy.html만 나와요)
4. 나온 폴더 통째로(`.github/workflows/keepalive.yml` 포함) `hye-market/<업체ID>-order` 저장소에 올리고 GitHub Pages 켜기 → Actions에서 keepalive 1번 수동 실행

## basics → PRO 업그레이드
1. 같은 업체로 `make_shop.py ...` (`--basics` 없이) 다시 만들기
2. 업체 저장소의 `index.html`·`privacy.html`을 바꾸고 `ledger.html`을 더하기 (DB 작업 없음, 로그인 그대로)

## basics 틀 다시 만들기 (체험상점 basics가 바뀌었을 때)
```bash
python3 scripts/build_basics.py demo-basics template-basics
python3 scripts/make_shop.py 테스트상점 abcdefghijklmnopqrst sb_publishable_TEST /tmp/b --basics
python3 scripts/smoke_test_basics.py /tmp/b <npm 자료 폴더> [크롬 경로]   # 19개 항목
```
`build_basics.py`는 체험상점·체험 서버 정보가 하나라도 남으면 멈춰요.

## 기존 3업체를 PRO로 바꿀 때 (혜 확인 후)

1. 업체 Supabase SQL Editor에서 `sql/upgrade-to-pro.sql` 실행 (주문·고객 데이터는 그대로)
2. `make_shop.py`로 만든 `index.html`·`ledger.html`·`privacy.html`로 교체 (로그인은 그대로 유지)

## 오더 PRO가 바뀌었을 때 틀 다시 만들기

```bash
python3 scripts/build_template.py ../order/index.html template/index.html
python3 scripts/make_shop.py 테스트상점 abcdefghijklmnopqrst sb_publishable_TEST /tmp/shoptest
python3 scripts/smoke_test.py /tmp/shoptest <npm 자료 폴더>
```
`build_template.py`는 바꿀 자리를 정확히 찾지 못하면 멈추고 어느 부분인지 알려 줍니다.

## 체험상점 (demo/)
- https://hye-market.github.io/vendor-order-pro/demo/ — 혜마켓 live-order 서버의 `demo` 업체 칸 (혜마켓 데이터와 분리)
- `make_shop.py 체험상점 pderfthftwkemhyxwrzx <키> demo --auth-key=demo-vendor-pro-auth` 로 만듦 (같은 주소의 혜마켓 오더 로그인과 섞이지 않게)
- live-order에는 혜마켓 가계부 연동(ledger_archive)이 따로 있어서, 체험상점 가계부는 `vendor_ledger_for_demo` 마이그레이션으로 표·함수만 따로 추가함 (sql/ledger-addon.sql 을 live-order에 실행하지 말 것)

## 체험상점 basics (demo-basics/)
- https://hye-market.github.io/vendor-order-pro/demo-basics/ — 지금 3업체(토마토·찌누네·러브유어룩)가 쓰는 **기본(basics) 오더** 그대로, 업체명만 「체험상점」
- 소스: `hye-market/loveyourlook-order` index.html·privacy.html에서 업체명·서버 주소·공개 키만 바꿈 + 로그인 보관 이름 `demo-vendor-basic-auth` (같은 주소의 혜마켓 오더·PRO 체험상점 로그인과 섞이지 않게)
- 서버: live-order 프로젝트의 `basic` 업체 칸 (아이디 `basic` = basic@liveorder.local). 혜마켓·PRO 체험상점(`demo`) 데이터와 분리
- 예시 데이터: PRO 체험상점 주문 73건·원가 8·고객 3·메모를 복사 (혜 시험 주문 노노·나나 제외)
- 데모에만 추가(2026-12-03): 상단 노란 「혜랑이 문의」(폰은 「문의」, 로그인 화면에도) → 오픈카톡, 보라 「PRO 업그레이드」(폰은 「PRO」) → PRO 기능 안내 창 + 「PRO 체험해 보기」(../demo/)·「업그레이드 문의」. 사용법에 「문의·PRO」 탭 추가. 실제 3업체 basics 앱에는 아직 넣지 않음
- 필요 없어지면 `basic` 계정·shop 삭제
