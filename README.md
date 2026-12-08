# 오더혜 — 타업체 오더 (basics · PRO)

## ⭐⭐ 새 업체 = 셀러헬퍼식 (2026-12-04~): 앱 하나 · 아이디로 로그인 · 서버 하나
- **업체 주소: https://orderhye.github.io/app/** → 오더혜가 만들어 준 **아이디·비밀번호**로 로그인하면 그 업체·판(basics/PRO) 화면이 자동으로 열려요. **업체 코드·업체 가입 없음**
- **오더혜 관리 (2026-12-08~, 예전 「오더혜주문관리」+「오더혜관리」를 한 프로그램으로): https://orderhye.github.io/app/admin.html** (예전 주소 hye-market.github.io/vendor-order-pro/admin/ 도 자동으로 여기로)
  - **왼쪽 메뉴**: 주문관리(대시보드·고객·일정·상담·결제·통계) / 관리(앱 업체·체험상점·서버) / 설정·사용법. 폰은 왼쪽 위 ☰
  - **로그인 한 번**: hye-market + 비밀번호 → 주문관리 서버(hyemarket-tax)와 관리 서버(live-order)에 함께 들어가요. 비밀번호가 다른 쪽은 그 메뉴 안에서 한 번 더 넣어요
  - **서로 자동 반영**: 주문관리 고객의 업체 코드·업체명·판(basics/PRO)·결제 방식·다음 결제일(이용료 낸 기간)·상태(해지·정지) ↔ 앱 업체. 관리에서 업체를 추가하면 주문관리 고객도 자동 생성(담당자·전화·첫 결제일). 체험 계정을 고객에게 주면 체험 끝나는 날도 같이. 바뀐 칸만 보내서 서로 덮어쓰지 않아요
  - **사용현황**: 관리의 앱 업체(아이디 로그인)와 예전 주소 업체(토마토·찌누네·러브유어룩)를 함께 보여줘요 (예전엔 앱 업체가 「업체 목록 없음」으로 보였음)
  - **업체 삭제** (앱 업체 「관리」 → 맨 아래 「업체 삭제」): 업체 코드를 한 번 더 적어야 지워져요 → 지우기 전 데이터 파일을 기기에 먼저 내려받고, 서버에도 30일 보관(`hub_deleted_shops`). 주문관리 고객은 「같이 지우기 / 남기기(해지로)」 선택. 데모·체험·혜마켓은 못 지움. 서버 함수 `hub_delete_shop`
  - **캘린더 일정 추가·삭제 (3.1)**: 날짜 누르기 → 「일정 내용」 + 고객(또는 「내 일정」) → 「일정 추가」. 목록의 「삭제」(한 번 더 확인)·「완료」. 내 일정은 crm_settings.data.events, 고객 일정은 고객 schedules
  - **체험상점 설정** (관리 → 체험상점): 데모용 PRO·basics와 체험 계정 20개의 상점 이름·은행·예금주·계좌·택배비·안내 문구를 바꿔요. 한 개씩 또는 「한 번에 바꾸기」(전체/PRO만/basics만). 진짜 같은 계좌가 들어가 있으면 빨간 안내 + 「체험용 가짜 계좌로」. 서버 함수 `hub_demo_get`·`hub_demo_cfg`(정해진 칸만)·`hub_demo_reset`(초기화 버튼)
  - 업체 추가 (이름·코드·아이디·숫자 4자리·basics/PRO·월정액/무료) → **카톡 안내 문구가 바로 나와요** (복사 버튼)
  - 업체 「관리」: PRO↔basics, 월정액/무료, **정지/다시 열기**, 이용료 낸 기간·메모, 비밀번호 새로 만들기, 이 업체 데이터 내려받기
  - 위쪽: 사용 중 업체·이번 달 받을 이용료·앱 업체 주문 수·**서버 공간(무료 500MB) %**·보안 점검·마지막 자동 백업·전체 내려받기
- **서버**: live-order(혜마켓 서버, 무료)에 업체별 칸으로 함께. 업체가 늘면(공간 70% 또는 하루 100건 업체 3곳) 오더혜 전용 유료(Pro) 서버로 통째로 옮겨요 (앱·아이디 그대로)
- **안전**:
  - 모든 업체 표가 「로그인한 업체 칸만」 잠금(RLS, my_shop) — 2026-12-04 실제 계정으로 시험: 다른 업체 주문·고객·설정·주소록·가계부 0건, 남의 칸 쓰기·관리자 기능·AI 토큰 모두 막힘
  - **정지하면 서버가 데이터를 안 내줘요** (화면을 우회해도 막힘). 다시 열면 그대로
  - 관리자 화면 「보안 점검」 = 업체 칸이 있는 모든 표의 잠금 상태를 자동 확인 (새 표를 만들면 꼭 통과해야 해요)
  - **매일 새벽 3:17 자동 백업** → 비공개 저장소 hub-backups (14일 보관, 오늘 기준 130KB). 관리자 화면 「전체 내려받기」로 혜 기기에도 보관 가능
- **무료 서버 주의**: 7일 안 쓰면 멈춤(혜마켓이 매일 써서 괜찮음) · 자동 백업 없음(위 백업으로 대신) · 한 달 전송량 5GB(Supabase 사용량 화면에서 확인, 큰 업체가 늘면 유료로)
- **전송량 아끼기 (2026-12-04)**: 앱이 「바뀐 주문만」 받아요 (basics·PRO·혜마켓 오더 모두)
  - 서버 orders 에 `updated_at`(바뀐 시각) 칸 + 자동 기록 (live-order, 추가만) → 다시 맞출 때 그 뒤에 바뀐 주문만, 지운 주문은 개수 비교 후 다를 때만 번호(id)만
  - 처음 열 때·기간 바꿀 때만 전체. 예전 서버(기존 3업체, 칸 없음)는 자동으로 지금처럼 전체
  - basics도 PRO처럼 「1분 안에 돌아오면 다시 받지 않기」 (카톡 보내고 돌아올 때마다 전체를 받던 것 고침)
- **오더혜 관리 왼쪽 메뉴 「사용법」** · 앱 로그인 화면 아래 「사용법」 펼치기
- 서버 설정 원본: `sql/hub-setup.sql` (추가만) · 백업 원본: `supabase/functions/hub-backup/index.ts` · 입구: `app/loader.js` (HUB) · 관리자: `app/admin.html`
- **체험용** 계정 basic01~10·pro01~10 도 같은 주소(app/)에서 로그인하면 내 체험상점이 열려요. **데모용**(홍보용)은 `?s=demo`·`?s=demo-basics` — 기기마다 24시간 (아래 「데모용 · 체험용」)
- **기존 3업체(토마토·찌누네·러브유어룩)는 지금처럼** 각자 서버 + `?s=업체코드` 주소 (아래). 로그인 화면 「업체 코드로 들어가기」로도 들어갈 수 있어요
- 「서버 만들기 5분 안내」(orderhye.github.io/setup/)는 **전용 서버를 따로 원하는 업체용**으로만 남겨 둬요 (판매 페이지에서는 뺐어요)

## ⭐ 운영 한눈에 (기존 업체: 앱 하나, 업체는 코드로)
- **이름: 오더혜** (예전 「혜마켓오더」). 앱 화면·판매 페이지·홍보 이미지·사용법 모두 오더혜. 개인정보 안내의 수탁자 표기는 「오더혜 (운영: 혜마켓, 대표 김혜연)」 — 사업자 이름은 법적 표시라 함께 남겨요
- **주소**: 기존 3업체는 지금 주소 그대로 / **신규 업체는 새 주소 orderhye** (GitHub 조직 `orderhye` 준비되면 적용 — 아래 「새 주소 준비」)
- **앱 주소**: 신규 업체 **https://orderhye.github.io/app/?s=업체코드** · 기존 3업체 https://hye-market.github.io/vendor-order-pro/app/?s=코드 (두 주소 모두 같은 화면·같은 업체 목록 — 관리는 이 저장소 한 곳)
- **판매 안내**: **https://orderhye.github.io/** (예전 `…/vendor-order-pro/sales/` 는 새 주소로 자동 이동). 원본은 `sales/index.html` → `build_orderhye.py` 가 새 주소 첫 화면으로 복사
- **브랜드**: 모든 화면 상단 「오더혜」 로고 · by 오더혜 · 문의 = 오더혜 카카오톡 채널 https://pf.kakao.com/_xnwteX — `scripts/brand_ohye.py` (틀 만들 때 자동 적용)
- **가격 (카톡 문의로 신청 시)**: basics 설치 무료 · 월 4,900원(하루 163원) / PRO 설치 5,000원 · **오픈 특가 월 9,900원**(정가 15,000원, 하루 330원)
- **업체별 맞춤 기능 요청은 별도 청구** (화면 틀은 모든 업체 공통 — 맞춤 기능이 필요하면 설정값으로 넣거나 따로 견적)
- **업체 서버 만들기 5분 안내**: **https://orderhye.github.io/setup/** — 신청 업체에게 카톡으로 이 링크만 보내요. 업체가 Supabase 가입 → 서버(orderhye·Seoul) 만들기 → 혜 이메일을 **Developer**로 초대. Developer는 혜의 무료 2개 한도에 안 들어가요. 원본 `sales/setup/index.html` (초대 이메일 `inviteEmail`) → `build_orderhye.py` 가 복사
- **홍보 이미지**: `sales/promo.png` (2160×2700, 인스타 4:5) · 원본 `sales/promo/promo.html` (가격 바꾸면 다시 찍기, 카톡 문의 QR 포함) · 판매 페이지 공유 미리보기(og:image)에도 써요
- **기존 3업체(토마토·찌누네·러브유어룩) basics는 월정액 없이 무료** (`"billing": "free"`). 새 업체는 기본 월정액 (`"billing": "monthly"`)
- 업체 목록 = `app/s/업체코드.json` 한 파일씩 (업체명 · 서버 ref · 공개 키 · basics/pro · 무료/월정액 · 정지)
- 화면 = 앱이 `release/`(시험을 통과해 출시된 화면)를 불러와 업체 정보만 끼워 넣어요 → **출시 한 번이면 모든 업체에 반영**
  - 틀(`template/`·`template-basics/`)을 고쳐도 바로 나가지 않아요 → `scripts/release.py` 시험 통과 후에만 출시 (아래 「출시·되돌리기」)
- 데이터베이스는 업체마다 따로 (C안) → 한 업체 서버에 문제가 생겨도 다른 업체는 그대로

| 할 일 | 명령 (혹은 Claude에게 말하기) |
|---|---|
| 새 업체 등록 | `python3 scripts/add_shop.py <코드> <업체명> <ref> <sb_publishable_키>` (+ `--pro`) |
| basics → PRO | `python3 scripts/add_shop.py <코드> --pro` (DB 작업 없음, 데이터·로그인 그대로) |
| PRO → basics | `python3 scripts/add_shop.py <코드> --basics` |
| 이용료 미납 정지 | `python3 scripts/add_shop.py <코드> --pause` → 「잠시 멈춰 있어요」 화면 (데이터 보관) |
| 다시 열기 | `python3 scripts/add_shop.py <코드> --resume` |
| 무료로 / 월정액으로 | `python3 scripts/add_shop.py <코드> --free` · `--monthly` (기록용 — 화면은 같아요. 이용료 확인·정지 판단에 써요) |
| 업체 목록 | `python3 scripts/add_shop.py --list` |

등록 후 커밋·푸시하면 1~2분 뒤 적용. 업체에게는 `app/?s=코드` 주소만 보내면 돼요.

**등록된 업체**: tomato(토마토) · jjinune(찌누네) · loveyourlook(러브유어룩) = basics **무료** / demo(PRO 체험) · demo-basics(basics 체험) = 무료
- 기존 3업체가 PRO로 올라가면 `--pro` 와 함께 PRO 요금을 받을지 정해서 `--monthly` (무료 업체를 `--pro` 하면 스크립트가 알려 줘요)
- 예전 주소(`hye-market.github.io/tomato-order/` 등)는 앱 주소로 자동 이동, 로그인 그대로. 비상시 예전 화면: 각 저장소 `old.html`
- 서버 깨우기(7일 정지 방지): `.github/workflows/keepalive.yml` 이 3일마다 `app/s/` 모든 업체를 깨워요 (새 업체 자동 포함)

### 📋 앱주문관리 (혜 전용 고객·결제 관리) — https://hye-market.github.io/vendor-order-pro/admin/
- 송금링크·오더(basics·PRO)·세무·가계부를 주문한 **고객을 한곳에서** 관리 (업체 앱과는 따로 — 업체 화면에 영향 없음)
- 로그인: **판매허브(세무·가계부)와 같은 아이디** (`hye-market`). 판매허브 서버(hyemarket-tax)의 `crm_customers`·`crm_settings` 표에 저장, owner 계정만 열람 (`sql/crm-setup.sql`)
- 폰·PC 동시 사용 (실시간 반영), 인터넷 끊기면 기기에 보관했다가 자동으로 올림
- 기능: 오늘 챙길 일(결제 지남·납기 지남/오늘/○일 안·미입금·부분입금·만료 예정·체험 종료), 고객 한 줄 보기(업체명·등록일·고객명·유형·유입경로·버전·결제일·예치금), 정기결제 자동 연장+월정액 자동 청구, 예치금 자동 차감, 무료체험 인원·D-day·유료 전환, 안내 문자 복사, 캘린더, 상담·진행 보드, 결제 기록, 월별·상품별 매출, 오더혜 사용현황(`app/s/*.json` 을 읽어 PRO·basics·정지 표시, 결제 밀린 업체 「정지 명령 복사」)
- **판매 페이지 신청서** (orderhye.github.io `#apply`, 원본 `sales/index.html`): 무료체험·basics·PRO·상담 신청 → 판매허브 서버 `crm_applications`(넣기만 가능) → 앱주문관리를 열면 **고객으로 자동 등록**, 대시보드 「🆕 판매 페이지 새 신청」. 같은 전화번호 고객이 있으면 그 고객 상담 기록에 붙임. 스팸 막기: 같은 번호 10분 1번·같은 곳 1시간 5건·숨은 칸. 판매 페이지 고치면 `build_orderhye.py` 로 orderhye 저장소도 다시 만들어 푸시
- **신청서 문항**: 방송 플랫폼(여러 개)·하루 주문 수 → 고객 정보·목록·통계에 표시 (서버 `crm_applications.platforms·daily_orders`, `crm_apply` 10칸)
- **체험 계정 자동 짝짓기**: 무료체험 고객 「계정 배정·시작」 → 비어 있는 pro0N/basic0N 자동 배정(깨끗한 계정 먼저) + 14일 기간 + 「계정 문자」(주소·아이디·비밀번호). 비밀번호는 앱주문관리 설정(판매허브 서버, owner만)에만 저장. 유료 전환·해지 → 반납 → 「초기화 필요」 → `demo_reset` 명령 복사(live-order에서 실행) → 「초기화 완료」
- **월말 정산 엑셀**: 통계·결제 탭 맨 위, 시트 7장(요약·고객별 정산·입금·청구·미수 고객·예치금·상품별), 미수·예치금은 월말 기준. 엑셀 도구는 cdnjs xlsx 0.18.5 (SRI 고정, 누를 때만 받음)
- 상단 「❓ 사용법」 버튼 (폰은 ❓만)
- 업체 연결은 **업체코드**로 해요 → 업체가 자기 서버든 live-order 공용 서버든 똑같이 연결돼요
- 앱 안 「사용법」 탭에 자세한 설명. 파일 하나: `admin/index.html` (release 단계 없음, 업체 앱과 무관)

### 📱 폰·태블릿 입력칸 확대 막기 + 첫 화면 빨라짐 (2026-12-09) — 모든 화면
- **업체 화면 변화**: 아이폰·아이패드에서 주문 칸(이름·상품·가격 등)을 눌러도 화면이 저절로 커지지 않아요. 두 손가락으로 벌려 크게 보기는 그대로 돼요. 안드로이드는 원래 안 커져서 그대로예요.
- 적용 화면: 오더혜 PRO·basics·가계부·개인정보 안내, 업체 입구(app/), 오더혜 관리 3.0, 송금링크, 판매 페이지·서버 만들기 안내, 혜마켓 오더(hye-market/order)
- **빨라짐**: 엑셀 도구(약 880KB)를 첫 화면을 그린 뒤에 받아요 → 폰·느린 인터넷에서 로그인 화면이 더 빨리 떠요. 엑셀 버튼은 그대로 써요.
- 판매 페이지 신청서: 동의 체크칸을 손가락으로 누르기 쉽게 크게
- 원리·코드: `scripts/no_zoom.py` (여러 번 돌려도 같음). 틀 빌드(brand_ohye.py)가 자동으로 넣어서 틀을 다시 뽑아도 유지돼요. 새 화면을 만들면 `python3 scripts/no_zoom.py <파일>` 한 번.
- 시험: smoke_test_app.py 가 아이폰·아이패드(막음)·맥·안드로이드(그대로)와 엑셀 도구 준비를 확인해요.

### 💬 라방 댓글 (PRO, 2026-12-09) — 틱톡·유튜브 댓글이 자동으로 뜨고, 닉네임 누르면 주문 + 라벨
- **업체 화면**: 위쪽 **💬 댓글** (폰 바로 열기: 앱 주소 끝 `#댓글`). 틱톡/유튜브 고르기 → 틱톡 아이디(최근 5개 기억, 계정 바뀌면 새 아이디만) 또는 유튜브 채널(@아이디·방송 주소, 기억) → 「연결」. 상품·사이즈·가격(⭐ 즐겨찾기 버튼) 정하고 **닉네임** 누르면 주문(입금 전) + 라벨 출력. 「주문+라벨 / 주문만 / 라벨만」, 「틱톡 @아이디로」. 거파·주의 고객 표시·확인. 누른 줄 ✓
- **댓글 서버** `comment-server/` (Node, Render 무료 `render.yaml`, 주소 https://orderhye-comments.onrender.com — 다르면 업체 설정 `cmtUrl`): 유튜브(youtube-chat, API 키 없음)·틱톡(tiktok-live-connector, 비공식·EulerStream 서명 무료 한도, 환경변수 `EULER_API_KEY` 넣으면 유료 한도). 받은 댓글은 저장 없이 그 업체 Supabase 실시간 방 `cmt-<shop_config.data.cmtKey>` 으로 방송(공개 키). 오더혜 로그인 토큰을 그 업체 서버에 확인 → 등록 업체(`comment-server/refs.json` + `app/s/*.json`)만. 앱이 2분마다 ping, 10분 소식 없으면/방송 끝나면 자동 종료. 무료 서버는 15분 쉬면 잠들어서 첫 연결 30초쯤
- 업체 틀 CSP connect-src 에 `https://*.onrender.com` 추가 (build_template.py)
- **2026-12-09 보강 (팝오더 비교)**: 수량 칸 추가 · **댓글 속 사이즈·수량 자동 읽기**(「L 2개」「블랙 m 두 개」「66 x2」「프리」 → 닉네임 옆 파란 칸, 정한 칸이 색이면 「아이보리 L」로 합침) · 「**2번**」 = ⭐ 즐겨찾기 2번 상품·가격 · 「주문 댓글만」 보기 · 주문 댓글 알림음 · 위쪽 **댓글●/라벨 PC●** 연결 불빛. 설정은 기기별(localStorage `ho-cmt`: q·rd·only·beep)
- **라벨 내용**: 닉네임 · 상품 · 사이즈 · 수량(1개도 표시) · 금액(합계, 50mm 이상 여러 상품이면 줄마다), 아래 줄 날짜·입금✓·**첫 주문 / N번째(몇 번째 방송) / VIP**(출력 화면 「고객 표시」 체크, 기본 켬). 「라벨만」도 상품 칸·사이즈·수량을 그대로 찍음
- 시험: `cd comment-server && npm i && node test.mjs` (13개) · 앱 화면은 `smoke_test_label.py` (라벨+댓글+사용법 86개)
- 새 업체 서버(업체마다 따로)를 만들면 `comment-server/refs.json` 에도 ref 추가 (live-order 업체는 그대로 됨)

### 🖨 라벨기 연결 (PRO, 2026-12-08) — 닉네임 누르면 스티커가 바로 나와요
- **업체 화면**: 위쪽 **🖨 라벨** 버튼(출력 PC와 연결되면 초록 점) · 주문 목록 고객 이름 옆 **🖨** · 「주문을 넣으면 바로 출력」(기기마다 켜기)
- **출력 PC**(라벨 프린터를 USB로 꽂은 PC): 🖨 라벨 → 「이 PC를 출력 PC로」 → 라벨 출력 화면(주소 끝 `#printer`). 크기(40×30·50×30·60×40·70×50·100×50 또는 직접)·글자 크기·금액·고객 표시 넣기·미리보기·테스트 출력·최근 출력 「다시」
- **인쇄창 없이 찍기**: 크롬 바로가기 대상에 `--kiosk-printing --user-data-dir="C:\ohye-printer" --app=<앱 주소>#printer` (앱 사용법에 복사 버튼). 윈도우 기본 프린터 = 라벨 프린터, 드라이버 용지 = 라벨 크기
- **동작 원리**: 서버 표를 새로 만들지 않아요(스키마 변경 없음). Supabase 실시간 **방송**(broadcast)으로 「출력 요청」을 보내고 출력 화면이 「찍었어요」 답을 돌려줌(6초 안에 답 없으면 알림). 방 이름 = 업체 설정 `shop_config.data.printKey`(처음 출력 PC 켤 때 자동 생성, 비밀 열쇠) → 다른 업체가 엿볼 수 없음. 출력 PC가 꺼져 있으면 「이 기기로 인쇄」로 그 자리에서 인쇄창 인쇄
- 시험: `python3 scripts/smoke_test_label.py <PRO 업체 폴더> <npm 자료>` (40개). 라벨 설정은 기기별 저장(localStorage `ho-lbp`). 실제 서버에서 방송·접속 표시·답 확인 시험 완료(2026-12-08)
- 다음 단계: 프린터 모델 확인 (댓글 자동 수집은 💬 라방 댓글로 완료)

### 🆕 PRO 1.2 · basics 1.1 추가 (2026-12-08 저녁) — 즐겨찾기 · 차액 고객 모아보기 · 달러 정산서
- **⭐ 상품 즐겨찾기**: 「주문 입력」 아래 줄. 상품·사이즈·단가를 채우고 「+ 지금 상품 저장」 → 버튼 하나로 저장(최대 30개, 업체 설정 `shop_config.data.favProds` = **모든 기기 공유**). 버튼 누르면 칸이 채워지고 「상품·가격 고정」이 켜져서 고객명만 쓰고 엔터. 키보드 **Alt+1~9**. 지금 쓰는 상품은 노란 테두리. 버튼 옆 ‹(앞으로 옮기기)·×(빼기)
- **₩ 입금 차액 고객 칸**: 차액이 남은 고객만 모여요(미입금 칸 아래). 부족·더 받음 합계, 고객별 📋 안내 문구 복사, ✓ 해결(입금액을 상품액으로 맞춰 칸에서 빠짐), 「○명 한 번에」. PRO는 고객별 복사 창 + 문구 바꾸기(⚙ 설정 「입금 차액」 `templateDiff`, 칸 {가게}{고객}{날짜}{금액}{입금액}{차액}{안내}{계좌}). PRO 출고 요약 「입금 차액 ○명」 누르면 이 칸으로 이동
- **🌐 달러 정산서**: 「달러 함께 보기」가 켜져 있으면 고객 정산서 카톡 복사에 「(≈ $)」, 「🌐 달러 정산서」 버튼 = 영문 INVOICE(품목·₩·$·환율) 복사, 엑셀에 「단가($)·합계($)」 칸 + ₩/$ 합계
- **📂 방송별 즐겨찾기 세트**: 즐겨찾기 줄 끝 「📂 방송 세트」 → 이름 적고 「지금 즐겨찾기 ○개 저장」(같은 이름이면 덮어씀, 20세트) → 방송 시작 때 「불러오기」로 즐겨찾기 줄 통째로 바꾸기(PRO는 되돌리기). 저장 = `shop_config.data.favSets` [{n, L}] — 모든 기기 공통
- **📨 차액 안내 보냄 · ⏰ 다시 안내**: 차액 칸에서 안내 문구를 복사하면(고객별·한 번에) 「📨 M/D 안내함」, 이틀(48시간) 지나도 차액이 남으면 「⏰ 다시 안내」 + 칸 맨 위 + 앱 열 때 알림 1번. ✓ 해결하면 기록도 지움. 저장 = `shop_config.data.difSent`(「날짜|고객」→시각, 차액이 없어진 고객 기록은 다음 저장 때 자동 정리)
- **🌐 해외 고객 자동 달러 정산서**: 「고객 정산서」에서 고객 고르고 「🌐 해외 고객」 체크 → 그 고객만 「카톡용 복사」 = 영문 달러 INVOICE, 엑셀 = 단가($)·합계($) 칸 (「달러 함께 보기」를 꺼 둬도 그 고객만). 환율이 없으면 원화 그대로 + 「설정에서 환율을 넣어 주세요」 안내. 고객 목록에 🌐. 저장 = `shop_config.data.abroadNames`
- 환율 예비 주소를 `api.frankfurter.dev/v1` 로 바꿈(예전 .app 주소가 옮겨감). CSP 도 함께

### 🆕 PRO 1.2 · basics 1.1 (2026-12-08) — 혜마켓·타업체 PRO·basics·체험상점 모두
- **🏷 버전 표시**: 화면 맨 아래 가운데 `오더 PRO 1.2 · 빌드 ○○` / `오더 basics 1.1 · 빌드 ○○` (빌드 번호는 `build_template.py`·`build_basics.py`가 찍어요). 업체가 문의할 때 이 줄을 알려 달라고 해요
- **💵 달러(환율)**: ⚙ 설정 「달러·환율」 → 「달러 금액 함께 보기」 + 환율(직접 입력 또는 「오늘 환율 불러오기」 = open.er-api.com, 안 되면 api.frankfurter.dev/v1). 숫자 카드·입력 합계·고객 묶음 줄(basics는 당일 고객별)에 「≈ $」, 입력칸 「$ 달러 단가」 → 원 단가(10원 단위). 저장·정산은 언제나 원. 앱 열 때 하루 2번까지 자동 업데이트(사장님 계정). 문구 {달러} 칸·「금액 옆 달러 같이 쓰기」. CSP connect-src 에 두 환율 주소 추가
- **₩ 입금액 차액**: PRO는 주문 리스트 고객 묶음 줄 「₩ 입금액」, basics는 「당일 고객별 구매·입금」 이름 옆. 실제 입금액을 적으면 「차액 ○원 부족」(빨강)·「더 받음」(파랑)·「✓ 금액 일치」. 「입금 체크도 같이」 기본 켬. PRO는 출고 요약 「입금 차액 ○명」·주문내역 안내 문구에 차액 자동. 저장 위치 = `shop_config.data.depAmt`(「날짜|고객」→금액, 6개월 지난 기록 자동 정리) — **서버 칸 추가 없음**. 설정 「입금 차액」에서 끄기
- **📌 상품·가격 고정**: 「주문 입력」 제목 옆 스위치. 켜면 상품·사이즈·단가가 남고 **고객명만 쓰고 엔터 = 바로 추가**. 기기에 기억(`ho-pin`)
- **화면 정돈**: 숫자 카드 6개 한 줄(넓은 화면)·월 카드 옅은 바탕, 표 제목 작게. basics 입력칸 PRO처럼 아래 줄(입금|카드 · $ · 합계 · 주문 추가), 일별 그래프 낮게(높이 170)
- basics 설정 저장이 다른 설정값(입금액 기록 등)을 지우지 않게 합쳐서 저장하도록 고침

### 데모용 · 체험용 (2026-12-05)
| | 데모용 (홍보용) | 체험용 (지정) |
|---|---|---|
| 계정 | `demo`(PRO) · `basic`(basics) — **누구나 같은 아이디** | `basic01`~`10` · `pro01`~`10` — 앱주문관리에서 **고객 한 명에게 지정** |
| 주소 | `app/?s=demo` · `app/?s=demo-basics` (오더혜 로그인 화면 「오더 PRO 데모」「오더 basics 데모」) | `app/` 에서 아이디로 로그인 |
| 기간 | **기기마다 처음 연 때부터 24시간** → 「데모 시간이 끝났어요」(무료체험 신청·오더혜 문의) | 24시간 제한 없음 (14일 체험은 앱주문관리) |
| 표시 | 로그인 화면 노란 「데모용」 안내 · 아래쪽 「🎈 데모용 · 남은 시간」 띠 | 오더혜 로그인 화면 「체험용」 안내 · 아래쪽 「🧪 체험용」 띠 |

- **서버가 막아요** (`sql/demo-limit.sql`, live-order 마이그레이션 `demo_limit_24h`): 화면이 요청마다 기기 번호(`x-ohye-device`)를 같이 보내고, `my_shop()`이 그 기기의 24시간 안에서만 데이터를 내줘요. 다시 로그인해도, 같은 기기·같은 인터넷의 시크릿 창으로도 시간이 이어져요(연결 주소+브라우저 종류로 묶음). 다른 사람(다른 기기·인터넷)은 새로 24시간
- 기기 기록 표 `demo_devices`는 서버만 읽어요(앱에서 못 봄). 백업 대상 아님(기록용)
- 혜 관리자 화면 「데모용 · 체험용」 칸: 사용 중·끝난 기기 수, 오늘 새로 들어온 기기, **시간 바꾸기**(1~720시간), **기기 기록 지우기**(두 번 눌러야 — 모두 처음부터 다시 24시간)
- 시간을 없애려면(혜가 직접 보여 줄 때 등) live-order SQL `update shops set demo_hours = null where id = 'demo';` · 다시 걸기 `= 24`
- 예전 데모 주소 `…/vendor-order-pro/demo/`·`demo-basics/` 는 새 데모(`app/?s=…`)로 자동 이동 (demo-basics 원본의 이동 줄은 `build_basics.py`가 판매본에서 빼요)
- 화면 쪽 원본: `app/loader.js` 「데모(홍보용)·체험용」 (화면 틀 release/ 는 그대로). 시험: `smoke_test_app.py` (데모 표시·기기 번호·24시간 끝 화면·다시 로그인해도 막힘·체험용 띠·관리자 칸)
- **보낼 링크** (관리자 화면 「데모용 · 체험용」 칸 아래 「복사」):
  - 베이직 데모(홍보용) `https://orderhye.github.io/app/?s=demo-basics` · 프로 데모(홍보용) `https://orderhye.github.io/app/?s=demo`
  - 베이직 체험용 로그인 `https://orderhye.github.io/app/?trial=basics` · 프로 체험용 로그인 `https://orderhye.github.io/app/?trial=pro` (「오더 ○○ 체험 로그인」 제목, `&id=pro03` 붙이면 아이디 미리 채움)
  - 판매 페이지 신청서 바로: `https://orderhye.github.io/#apply-trial` (`-basics`·`-pro`도 가능)
- **체험용 기간 (2026-12-05)**: 관리자 화면 → 「체험용 계정 보기」 → 체험 계정 「관리」 → 「체험 끝나는 날」(또는 오늘+7/14/30일, 기간 없음) → 「저장」. 그날(한국 날짜)까지 쓰고 다음 날부터 서버가 막고 화면은 「체험 기간이 끝났어요」 + **정식 신청서**(정식 PRO/basics, 데이터 그대로). 날짜를 늦추면 바로 다시 열려요. 체험 띠에 「○월 ○일까지 (D-n)」. `demo_reset`(초기화)하면 날짜도 비워져요. 서버: `shops.trial_until`, `hub_set_trial`, `my_shop()`·`hub_me()`
- **혜 기기 (데모 제한 없음)**: 관리자 화면 「이 기기 제한 없이」 → 그 브라우저의 기기 번호가 `demo_exempt`에 등록돼 데모를 시간 제한 없이 써요(띠에 「관리자 기기 · 시간 제한 없음」). 폰·PC, hye-market·orderhye 주소마다 각각. 「빼기」로 해제. 서버: `hub_demo_exempt`
- **끝 화면·데모 띠에서 바로 신청**: 데모가 끝나면 그 화면 안에 신청서(무료체험/바로 정식), 데모 중에도 띠의 「무료체험 신청」으로 열림. 보내면 판매 페이지 신청서와 같은 `crm_apply`(앱주문관리 자동 등록, 쪽 이름 `app-demo-end:pro` 등)
- 앱주문관리 「계정 문자」의 {체험주소}는 배정한 계정에 맞춰 `…/app/?trial=pro&id=pro03` 처럼 자동으로 바뀌어요(설정의 체험 주소가 …/app/ 일 때)
- live-order 마이그레이션: `demo_limit_24h` · `trial_until_and_demo_exempt` · `demo_reset_clears_trial_until` (원본 `sql/demo-limit.sql`)

### 체험 계정 (basics 10 · PRO 10)
- 아이디 `basic01`~`basic10`(basics 체험) · `pro01`~`pro10`(PRO 체험), 비밀번호는 숫자 4자리 — **목록은 혜에게만 따로 전달 (이 공개 저장소에 적지 않아요)**
- 계정마다 자기 체험상점(`demo-b01`~, `demo-p01`~)이 있어서 여러 사람이 동시에 써도 섞이지 않아요. 예시 주문 72건 · PRO는 판매채널·가계부·택배 주소록 예시 포함, 계좌는 가짜(체험은행)
- 체험용 주소: `https://orderhye.github.io/app/` (아이디로 로그인). `?s=demo-basics`·`?s=demo` 는 **데모용**(홍보용, 기기마다 24시간)이에요
- 다음 사람에게 주기 전 초기화: live-order SQL `select public.demo_reset('demo-p01', true);` (basics는 `demo-b01`, false)
- 비밀번호 바꾸기/계정 추가: `select public.demo_account('pro01','새4자리','demo-p01',true);` (함수는 로그인한 사람·외부에서 못 불러요)

### 💸 오더혜 전용 송금 페이지 (2026-12-05)
- **주소: https://orderhye.github.io/pay/** — 이 주소 하나가 곧 송금 링크예요 (뒤에 아무것도 안 붙여도 오더혜 계좌로 열려요)
- 화면: 오더혜 대표 이미지가 위쪽에 그라데이션으로 흐려지며 들어가고(찌누네 송금과 같은 방식), 왼쪽 위 「by 혜랑이」 · 오른쪽 위 「오더혜 문의」(카톡 채널)
- 받는 계좌: 카카오뱅크 · 혜마켓 (코드 `pay/index.html` 의 `DEF` 한 줄만 고치면 바뀜)
- QR 만들기 화면: `https://orderhye.github.io/pay/?make=1` (기본 계좌면 짧은 링크, 다른 계좌면 `?b=&a=&n=` 긴 링크)
- **업체 앱 상단 「오더혜 송금」 버튼 (2026-12-08)**: PRO·basics(데모·체험 포함) 위쪽 노란 「오더혜 문의」 바로 옆 초록 버튼(폰은 「송금」) → https://orderhye.github.io/pay/ 새 창. 사용법 「오더혜 송금」 한 줄도 함께. `scripts/brand_ohye.py` 가 틀마다 넣어서 틀을 다시 뽑아도 유지. 로그인 화면에도 초록 「이용료 송금 (오더혜 송금링크)」 (basics는 「오더혜 문의」 아래, PRO는 「오더혜 문의」와 함께)
- 원본은 `pay/index.html` → `scripts/build_orderhye.py` 가 orderhye.github.io/pay/ 로 복사해요 (예전 주소 hye-market.github.io/vendor-order-pro/pay/ 에서도 열림)
- 왼쪽 라벨은 요청에 따라 「by 혜랑이」 (다른 오더혜 화면은 「by 오더혜」)
- **배송비 없음 (2026-12-05)**: 배송비 체크칸 4개·배송비 줄을 모두 뺐어요. 합계 = 상품 합계
- **체크로 고르기 (2026-12-05)**: 상품 입력 대신 체크 4개 — 오더혜 베이직 4,900원 · 오더혜 프로 9,900원 · 오더혜 프로 설치비 5,000원(처음 1회) · 추가(금액은 고객이 직접 입력). 고른 항목과 **총 합계**가 아래에 바로 나와요. 금액은 `pay/index.html` 의 `PLANS` 에서 바꿔요

### 새 주소 orderhye (완료)
- GitHub 조직 `orderhye` · 저장소 `orderhye/orderhye.github.io` (Claude 앱은 이 저장소에만 권한)
- 새 주소에는 입구(`app/index.html`·`ledger.html`·`privacy.html`)만 있고, 화면·업체 목록·loader.js 는 이 저장소에서 불러와요
- 입구 다시 만들기: `python3 scripts/build_orderhye.py <orderhye.github.io 폴더>` → 그 저장소에 커밋·푸시 (거의 바꿀 일 없음)
- 업체 등록·출시·되돌리기는 지금처럼 이 저장소에서 → 두 주소 모두 반영

### 출시·되돌리기 (안정성)
| 할 일 | 명령 |
|---|---|
| 출시 (시험 통과해야 반영) | `python3 scripts/release.py --assets <npm 자료> [--chrome <크롬>]` → 커밋·푸시 |
| 바로 전 버전으로 되돌리기 | `python3 scripts/release.py --rollback` → 커밋·푸시 |
| 지금 출시 버전 | `python3 scripts/release.py --status` (`release/VERSION.json`) |
- 시험(앱 30 · basics 19 · PRO 71) 중 하나라도 실패하면 출시가 취소되고 업체 화면은 그대로예요
- 업체 기기에는 마지막으로 잘 열린 화면이 보관돼요 → GitHub·인터넷이 느리거나 끊겨도 10초 안에 보관본으로 열려요 (주문 저장은 업체 서버라 인터넷 필요)
- 잘린 파일은 쓰지 않아요 (끝까지 받은 화면만 사용)
- 다른 Claude 대화도 같은 규칙: 저장소의 `CLAUDE.md`

### 저장공간 (걱정 없음)
- 앱 화면: GitHub 저장소 약 3MB (한도 1GB). 업체가 늘어도 늘지 않아요 (업체당 `app/s/코드.json` 1KB 미만)
- 주문 데이터: 업체마다 자기 Supabase 무료 서버 500MB. 주문 1건 약 275바이트 → 약 170만 건 (혜마켓 9개월 1,280건 기준 수백 년치)
- 앱 안 「사용량」에서 업체별 서버 사용량 확인 가능 (storage_usage)
- 업체 수가 늘어도 서로의 공간을 나눠 쓰지 않아요 (C안)

### 앱 동작 (app/)
- `app/index.html`·`ledger.html`·`privacy.html` + `app/loader.js` (전역 변수 없음)
- 업체 코드: 주소 `?s=` → 없으면 이 기기에 기억한 코드 → 없으면 코드 입력 화면. 로그인 화면 아래 「업체 코드 바꾸기」
- 빠르게: 지난번 업체 정보로 화면 틀을 미리 받아 두고(동시 요청), 인터넷이 잠깐 끊겨도 지난 정보로 열어 봐요
- 로그인 보관 이름 = `sb-<ref>-auth-token` (예전 업체 주소와 같아서 다시 로그인 안 해도 돼요). 체험상점만 `authKey` 따로
- PRO 「새 버전」 알림은 실제 PRO 틀(`template/index.html`)과 비교, 새로고침해도 업체 코드 유지
- basics에서 가계부 주소를 열면 「PRO 기능이에요」 안내

### 시험
```bash
python3 scripts/smoke_test_app.py <npm 자료 폴더> [크롬 경로]      # 앱: 코드·basics·PRO·가계부·정지·끊김·폰 30항목
python3 scripts/make_shop.py 테스트상점 abcdefghijklmnopqrst sb_publishable_TEST /tmp/p && python3 scripts/smoke_test.py /tmp/p <npm 자료>   # PRO 70항목
python3 scripts/make_shop.py 테스트상점 abcdefghijklmnopqrst sb_publishable_TEST /tmp/b --basics && python3 scripts/smoke_test_basics.py /tmp/b <npm 자료> [크롬]   # basics 19항목
```
npm 자료 폴더: `npm pack @supabase/supabase-js@2.119.2 xlsx@0.18.5 pretendard@1.3.9` 를 각각 `<이름>/package/` 로 풀기

---

# 틀 만들기 (개발용)

혜마켓 **오더 PRO**(`hye-market/order`)를 바탕으로 만든 업체용 틀입니다.

- 기준 소스: `hye-market/order` 커밋 `105a5d1` (🏷 하단 버전 · 💵 달러(환율) · ₩ 입금액 차액 · 📌 상품·가격 고정 · 숫자 카드 한 줄 화면 정돈 + 🧾 원가표 일별 매출 아래·원그래프 채널 거르기·이번 달 비율·그래프 이미지 저장 + 🍩 채널 원그래프·그래프 접기·그래프 크기 설정·두 칸 배치 + 📡 채널·일별 그래프 작게 + 📡 채널 색 통일·전년 대비 ▲▼%·평균선·일별 매출 월 이동 + 채널별 매출 월별·연도별 그래프 + 📦 보관 출고·킵 안내·보관 ○일째 + 전문가형 주문 입력칸·연속 입력·단가 쉼표·빠른 금액·주문 리스트 정돈 포함)
- **정식 판매본 PRO 1.2** — 체험 계정·예시 데이터·혜마켓 서버 정보 없이 (틀에 `체험`·`demo-vendor` 글자가 있으면 `build_template.py`가 멈춤)
- 앱 이름: `「업체명」 오더 PRO`, 하단 서명 `by 오더혜`
- 사용법에 「앱 주소·업체 코드」 안내 (PRO는 `build_template.py`, basics는 `build_basics.py` 가 넣어요 — 틀을 다시 뽑아도 유지)

## 오더 PRO에서 바꾼 것

| 구분 | 내용 |
|---|---|
| 뺀 기능 | 공구 고객 (칸·버튼·필터·고객 창 체크·출고 알림·사용법·⚙ 설정 「공구 문구」 탭) — 코드 안 `FEAT_GROUP = false` |
| 판매본 표시 | 화면 맨 아래 가운데 둥근 표시 `오더 PRO 1.2 · 빌드 ○○` (basics는 `오더 basics 1.1 · 빌드 ○○`, 혜마켓은 `오더혜 PRO 1.2 · 빌드 ○○`), 사용법 「오더혜 문의」에 버전 번호 안내. 빌드번호는 틀을 만들 때마다 새로 찍혀서 업체 화면에 「새 버전이 나왔어요 · 새로고침」 알림이 떠요 |
| 끊은 연동 | 혜마켓 가계부·세무로 보내던 자동 전송 (업체 매출이 혜마켓 장부로 가지 않게) |
| 가계부 | 업체 전용 `ledger.html` — 상단 「가계부」 버튼을 누르면 **오더 화면 안에서 겹쳐 열림(같은 주소 iframe) → 오더 로그인 그대로, 로그인 칸 안 보임(폰 홈 화면 앱 포함)**. 「← 오더 PRO」·뒤로가기·Esc로 닫힘, Ctrl/⌘ 클릭은 새 창. 가계부를 주소로 직접 열어도 처음엔 「여는 중…」만 보이고 로그인 안 된 기기에서만 로그인 칸. 클릭재킹 막기는 같은 앱 안만 허용(`scripts/inapp_ledger.py`, 틀 다시 뽑을 때 자동 적용). 업체 서버에 저장, 오더 입금·카드 주문이 바로 매출로(동기화 없음), 하루 정리로 지운 주문도 보관분으로 남음. 판매허브 가계부(hyemarket-tax ledger) 화면을 옮김: 월간 대시보드·입력·고정비·연간·항목 설정·사용법·CSV |
| 택배 | 택배센터는 오더 안에서 바로 열림 (로그인 없음). 고객 삭제: 송장 목록·킵 고객·검색 결과 줄의 🗑, 송장 카드 「삭제」 → 확인 후 지우고 알림창 「되돌리기」로 되살림 (주문은 그대로). 여러 명: 「여러 명 선택 삭제」 → 줄 체크(「보이는 고객 모두」) → 「○명 삭제」, 되돌리기도 한 번에 |
| 킵 고객 칸 | 고객 한 명 = 늘 2줄 (① 이름·기한 꼬리표 · 보관 건수·금액 ② 보관 시작→기한 · 택배로 출고/안내 복사/풀기). 폰·태블릿처럼 칸이 좁으면 년도·아이콘·글자를 줄여서(「11-18 → 12-02」「택배 출고」「안내」) 3줄로 밀리지 않게 |
| 보안 | CSP·SRI(외부 파일 3개 고정)·클릭재킹 차단·referrer 숨김, 로그인 5번 틀리면 잠금, 4자리 PIN 지원(`lo-<PIN>-pin`), 🔑 비밀번호 변경·8자 안내 띠 |
| 그대로 | 자동 로그아웃 **없음**, 택배센터(LoIS 엑셀·송장·주소록), 킵 기한, 거파·주의 고객, 할인/쿠폰, 택배비 자동, 출고 방법(택배·위탁·바로출고), 판매채널, TOP 10 |
| 문의 | 상단 노란 「오더혜 문의」 → 카카오톡 채널 https://pf.kakao.com/_xnwteX (모든 업체 공통, 업체가 못 바꿈) |
| 문구 | 혜마켓·러버블 문구 → 업체명/「예전 프로그램」, 개인정보 링크는 업체 자기 `privacy.html` |

## 파일

```
template/index.html      틀 (자리표시 __SHOP_NAME__ · __SUPABASE_REF__ · __SUPABASE_KEY__)
template/ledger.html     가계부 틀 (오더와 같은 로그인 보관 이름 __AUTH_KEY__)
template/privacy.html    업체 개인정보 처리 안내 틀
sql/ledger-addon.sql     가계부 서버 준비 (설치·업그레이드 SQL에도 들어 있음)
sql/new-shop-setup-pro.sql  새 업체 DB 설치 (테이블 11 · 정책 14 · 함수 8 · 실시간)
sql/upgrade-to-pro.sql      기존 업체 DB(토마토·찌누네·러브유어룩) → PRO 구조로 (데이터 유지, 여러 번 실행해도 안전)
                            ※ 채널별 월·연 그래프의 「지난 주문」 합계용 함수(channel_month_totals)도 들어 있음 — 기존 PRO 업체는 이 SQL을 한 번 다시 실행하면 3개월 이전 주문까지 그래프에 나와요(안 해도 그래프는 불러온 주문으로 보여요)
scripts/build_template.py   오더 PRO index.html → 틀 다시 만들기 (PRO가 바뀌면 이걸로 다시 뽑음)
scripts/build_ledger.py     판매허브 가계부 → 업체 가계부 틀
scripts/make_shop.py        틀 → 업체 폴더 (index.html + ledger.html + privacy.html + .github/workflows/keepalive.yml)
scripts/smoke_test.py       가짜 서버로 화면 시험 (70개 항목, 가계부·태블릿 폭·보관·버전·설정 공구 탭 포함)
```

## 새 업체 서버 준비 (앱 등록 전에)

1. 업체 이메일 Supabase 계정 → 서울 프로젝트 → **Authentication → Users → Add user** (사장 계정, 4자리면 `lo-1234-pin`)
2. SQL Editor에 `sql/new-shop-setup-pro.sql` 붙여넣고 `SHOP_ID`·`SHOP_NAME`·`OWNER_EMAIL`만 바꿔 Run
3. PRO: `python3 scripts/make_shop.py 업체명 <프로젝트ref> <sb_publishable_키> out/<업체ID>`
   basics: 같은 명령 끝에 `--basics` (index.html·privacy.html만 나와요)
4. **앱 방식(추천)**: 위 3번 대신 `add_shop.py`로 등록만 하면 끝 (저장소 따로 안 만들어요)
   예전 방식: 나온 폴더를 `hye-market/<업체ID>-order` 저장소에 올리고 GitHub Pages 켜기

## basics → PRO 업그레이드
- 앱 방식: `python3 scripts/add_shop.py <코드> --pro` 후 커밋·푸시. 끝 (같은 설치 SQL이라 DB 작업 없음)
- 예전 3업체(토마토·찌누네·러브유어룩)는 예전 basics DB라서 **먼저** 아래 「기존 3업체를 PRO로 바꿀 때」의 SQL을 실행한 뒤 `--pro`

## basics 틀 다시 만들기 (체험상점 basics가 바뀌었을 때)
```bash
python3 scripts/build_basics.py demo-basics template-basics
python3 scripts/make_shop.py 테스트상점 abcdefghijklmnopqrst sb_publishable_TEST /tmp/b --basics
python3 scripts/smoke_test_basics.py /tmp/b <npm 자료 폴더> [크롬 경로]   # 19개 항목
```
`build_basics.py`는 체험상점·체험 서버 정보가 하나라도 남으면 멈춰요.

### basics 화면 디자인 (2026-12-04 — PRO와 같은 분위기)
- 바탕·글꼴·색을 PRO와 똑같이: 차분한 그래파이트 바탕, Pretendard 글꼴(숫자 폭이 같아 금액이 줄 맞춰 보여요), 포인트색 1개
- 위 제목: 「(업체명) 오더 **BASIC**」 (PRO는 「(업체명) 오더 PRO」) · 로그인 화면도 PRO처럼 왼쪽에 오늘 날짜 판
- 칸 제목은 이모지 대신 왼쪽 색 막대, 버튼은 이모지 대신 단색 아이콘 (PRO와 같은 그림)
- 숫자 칸: 판매총액 흰 글씨 · 입금 초록 · 미입금 빨강 / 폰 주문 카드: 「입금 | 카드」 한 묶음 버튼
- 브랜드 색 7가지도 PRO와 같은 차분한 색으로 (고른 색 이름은 그대로라 업체가 다시 고를 필요 없음)
- 기능·버튼 위치·데이터는 그대로 (겉모습만 바뀜). 디자인 바꾸는 스크립트 기록: basics 원본 `demo-basics/index.html`

## 기존 3업체를 PRO로 바꿀 때 (혜 확인 후)
1. 업체 Supabase SQL Editor에서 `sql/upgrade-to-pro.sql` 실행 (주문·고객 데이터는 그대로)
2. `python3 scripts/add_shop.py <코드> --pro` → 커밋·푸시 (로그인 그대로)

## 오더 PRO가 바뀌었을 때 틀 다시 만들기

```bash
python3 scripts/build_template.py ../order/index.html template/index.html
python3 scripts/make_shop.py 테스트상점 abcdefghijklmnopqrst sb_publishable_TEST /tmp/shoptest
python3 scripts/smoke_test.py /tmp/shoptest <npm 자료 폴더>
python3 scripts/make_shop.py 체험상점 pderfthftwkemhyxwrzx <키> /tmp/demo --auth-key=demo-vendor-pro-auth && cp /tmp/demo/index.html demo/   # PRO 체험상점도 같이
```
`build_template.py`는 바꿀 자리를 정확히 찾지 못하면 멈추고 어느 부분인지 알려 줍니다.

## 체험상점 (demo/)
- https://hye-market.github.io/vendor-order-pro/demo/ — 혜마켓 live-order 서버의 `demo` 업체 칸 (혜마켓 데이터와 분리)
- `make_shop.py 체험상점 pderfthftwkemhyxwrzx <키> demo --auth-key=demo-vendor-pro-auth` 로 만듦 (같은 주소의 혜마켓 오더 로그인과 섞이지 않게)
- 2026-12-03 정리: 예전 공용 체험상점 `demo` 의 실제 계좌·예금주·카드/결제 링크를 가짜(체험은행 123-456-789012)로 바꾸고, 실제 이름이 들어간 택배 주소록 2건·휴지통 2건·고객 합계를 지움. 예시 주문 72건(채널 섞음)만 남김
- live-order에는 혜마켓 가계부 연동(ledger_archive)이 따로 있어서, 체험상점 가계부는 `vendor_ledger_for_demo` 마이그레이션으로 표·함수만 따로 추가함 (sql/ledger-addon.sql 을 live-order에 실행하지 말 것)

## 체험상점 basics (demo-basics/)
- https://hye-market.github.io/vendor-order-pro/demo-basics/ — 지금 3업체(토마토·찌누네·러브유어룩)가 쓰는 **기본(basics) 오더** 그대로, 업체명만 「체험상점」
- 소스: `hye-market/loveyourlook-order` index.html·privacy.html에서 업체명·서버 주소·공개 키만 바꿈 + 로그인 보관 이름 `demo-vendor-basic-auth` (같은 주소의 혜마켓 오더·PRO 체험상점 로그인과 섞이지 않게)
- 서버: live-order 프로젝트의 `basic` 업체 칸 (아이디 `basic` = basic@liveorder.local). 혜마켓·PRO 체험상점(`demo`) 데이터와 분리
- 예시 데이터: PRO 체험상점 주문 73건·원가 8·고객 3·메모를 복사 (혜 시험 주문 노노·나나 제외)
- 데모에만 추가(2026-12-03): 상단 노란 「오더혜 문의」(폰은 「문의」, 로그인 화면에도) → 카카오톡 채널, 보라 「PRO 업그레이드」(폰은 「PRO」) → PRO 기능 안내 창 + 「PRO 체험해 보기」(../demo/)·「업그레이드 문의」. 사용법에 「문의·PRO」 탭 추가. 실제 3업체 basics 앱에는 아직 넣지 않음
- 필요 없어지면 `basic` 계정·shop 삭제

## 혜마켓 자체 프로그램 로고 (2026-12-03)
- 혜마켓 오더(`hye-market/order`, PRO 원본) · 판매허브 세무/가계부(`hye-market/hyemarket-tax`) · 혜마켓 라이브(`hye-market/live`) 모두 위쪽·로그인 화면에 **오더혜** 로고. 이름(혜마켓·판매허브)은 그대로
- 라이브 셀러 스튜디오 안내 문구도 「혜마켓오더」→「오더혜」
