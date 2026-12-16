#!/usr/bin/env python3
"""🆕 업데이트 소식 넣기 (여러 번 돌려도 같은 결과)

  python3 scripts/news.py <파일> [<파일> ...]

- 사용법 창 맨 앞에 「🆕 업데이트」 탭: 최근 바뀐 것을 날짜와 함께 쉬운 말로
- 업데이트가 새로 나오면(NEWS_ID 가 바뀌면) **24시간 동안** 주문 화면이 뜰 때마다 아래쪽에 알림 (혜 요청 2026-12-09)
  「🆕 업데이트 · (첫 줄 제목)  [자세히] [✕]」 → 「자세히」 = 사용법 「🆕 업데이트」 탭
  - 24시간은 그 기기에서 새 업데이트를 처음 본 때부터 (며칠 만에 앱을 연 기기도 24시간 볼 수 있게)
  - ✕ / 자세히 = 이번에만 닫기 (앱을 다시 열면 24시간 안에는 또 보여요)
  - 24시간 동안 위쪽 「사용법」 버튼에 빨간 NEW 표시 + 사용법 창이 「🆕 업데이트」 탭으로 먼저 열려요
- 다른 작업에서 화면 코드의 소식 줄에 직접 넣은 소식·번호(ID)는 그대로 두고, 여기 NEWS 중 빠진 것만 더해요(번호는 큰 쪽)
- 새 업데이트를 알릴 때: 아래 NEWS 맨 앞에 한 줄 넣고 NEWS_ID 를 바꾼 뒤 틀 빌드(brand_ohye.py 가 자동으로 불러요)
  혜마켓 오더(hye-market/order)는 이 스크립트를 index.html 에 직접 한 번 돌려요.
- 줄마다 조건(need)이 있으면 그 기능이 있는 화면에만 들어가요 (예: 라방 댓글은 혜마켓 오더만)
"""
import json, re, sys

NEWS_ID = "2612180"
# (제목, 설명, 이 글자가 화면 코드에 있어야만 넣기)
NEWS = [
    ("12월 16일 · 방송 마감 버튼 (결과 한 장·미입금 안내·택배센터)",
     "「주문 입력」 제목 옆 「마감」을 누르면 그 방송의 주문·고객·판매·입금·미입금·많이 팔린 상품이 한 장으로 보여요. 같은 화면에서 「미입금 안내 한꺼번에」「택배센터로 넘기기」「결과 복사」를 바로 눌러요. 「마감하기」를 누르면 같은 날 다시 방송할 때 그 뒤 주문을 2회차로 따로 봐요. 자세히: 사용법 「방송 마감」 탭.", "lcBtn"),
    ("12월 16일 · 빠른 입력 (최근 고객·사이즈 버튼·a1 코드·같은 주문 경고)",
     "입력칸 아래 「최근 고객」 버튼(이 방송에서 방금 주문한 5명)과 「사이즈」 버튼이 생겼어요. 상품 칸에 「a1」처럼 코드만 쓰고 Enter 하면 「a1 …」 상품과 단가가 채워져요. 같은 고객·상품·사이즈가 30초 안에 또 들어오면 확인창이 떠요. 컴퓨터는 「단축키」(또는 ? 키)에서 단축키와 이 기기 평균 입력 시간을 봐요. 입력칸 Esc = 비우기. 자세히: 사용법 「빠른 입력」 탭.", "qe-row"),
    ("12월 15일 · 쇼핑몰 상시 상품 (방송 없이 판매)",
     "미니몰 관리 「내 라이브」 위 「＋ 상시 상품」으로 방송이 없어도 상품을 등록할 수 있어요. 등록한 상품은 방송이 없을 때 미니몰 첫 화면 「① 주문하기」에 나와 손님이 바로 주문해요(방송 중엔 방송 상품이 먼저).", "④-1 상시 상품"),
    ("12월 15일 · 쇼핑몰 무료배송 미션 · 입금 캡처 크게 보기",
     "미니몰 「① 주문하기」 ③ 입금 안내 위에 「무료배송 미션」 칸이 생겼어요. 미니몰 관리 → 설정 → 입금·배송의 「무료배송 미션 안내」에 문구를 적으면 손님 화면에 보이고(비우면 안 보여요), 설정에 넣은 유튜브·인스타·틱톡·문의(카카오 채널) 주소가 버튼으로 붙어요. 손님이 올린 입금 캡처는 「크게 보기」로 확대해 확인할 수 있어요. 택배센터 위쪽 「LoIS 대량접수 엑셀」 버튼 글씨가 안 보이던 것도 고쳤어요.", "⑤ 입금 캡처 확인"),
    ("12월 15일 · 가계부도 종이 톤으로",
     "PRO 가계부 화면이 어둡게 보이던 문제를 고쳤어요. 가계부도 오더 화면과 같은 밝은 종이 톤이고, 위쪽 「오더혜 문의」는 얇은 선 버튼이에요. 숫자·그래프·기능은 그대로예요.", 'id="ohye-premium"'),
    ("12월 15일 · 화면이 차분한 고급 톤으로",
     "로그인 화면과 앱 화면이 회색 종이·먹색 톤으로 바뀌었어요. 위쪽 로고는 Order Hye 로고, 큰 버튼과 왼쪽 메뉴는 먹색, 로그인 화면의 문의·송금 버튼은 얇은 선 버튼이에요. "
     "버튼 위치·기능은 하나도 안 바뀌었어요(입금 초록·미입금 빨강처럼 뜻 있는 색은 그대로). 앱 받는 곳: orderhye.github.io/download", 'id="ohye-premium"'),
    ("12월 15일 · 📲 오더혜 앱으로 설치 (홈 화면 아이콘)",
     "폰·태블릿·컴퓨터에 오더혜 아이콘을 만들 수 있어요. 받는 곳은 한 주소 orderhye.github.io/download (QR) — 기기를 알아서 구분해요. "
     "갤럭시는 「📲 오더혜 앱 설치」 → 「설치」, 아이폰은 사파리 공유(□↑) → 「홈 화면에 추가」, 컴퓨터는 크롬 주소창 오른쪽 설치 아이콘. "
     "아이콘으로 열면 주소창 없이 꽉 찬 화면이고, 기능이 바뀌어도 다시 받을 필요 없이 저절로 새 버전으로 열려요. 인터넷이 잠깐 끊겨도 아이콘을 누르면 열려요(아이폰은 아이콘에서 한 번만 다시 로그인).", "__SUPABASE_REF__"),
    ("12월 15일 · 📅 체크한 주문 날짜 옮기기",
     "「✏️ 주문 작업」 주문 리스트에서 주문 왼쪽 네모를 체크하면 위에 「📅 N건 날짜 변경」 버튼이 떠요. 누르고 날짜를 고르면 체크한 주문이 그 날로 옮겨져요(금액·입금 표시는 그대로). "
     "날짜를 잘못 넣었을 때, 킵 손님 주문을 다음 방송 날로 넘길 때 써요. 폰은 리스트 맨 위 「전체 선택」으로 한 번에 체크할 수 있어요.", "건 날짜 변경"),
    ("12월 15일 · 폰·태블릿 위쪽 버튼은 글씨로",
     "폰·태블릿에서 위쪽 버튼이 그림 대신 「택배」「고객」「엑셀」「사용법」「설정」「더보기」처럼 글씨로만 보여요. 무슨 버튼인지 바로 알 수 있어요(컴퓨터 왼쪽 메뉴는 그대로).", 'id="ohye-clean"'),
    ("12월 15일 · 🔁 연속 입력 (한 고객이 여러 개 살 때)",
     "「주문 입력」 옆 「연속 입력」을 켜면 주문을 넣어도 고객명이 그대로 남고 상품칸으로 바로 가요. 다음 고객으로 넘어갈 땐 고객명만 고쳐 쓰면 돼요. "
     "끄기 전까지 유지되고 기기마다 기억돼요. 컴퓨터에선 단가칸에서 Shift+Enter 로 그 한 번만 고객명을 남길 수도 있어요. 「상품·가격 고정」과 같이 쓰면 고객명·상품이 모두 남아요.", 'data-cont="b"'),
    ("12월 15일 · 📒 손익관리 (마진·비용·예상/확정 손익·대시보드)",
     "위쪽 「📒 손익」 버튼(주소 끝 #손익)으로 열어요. 업체(매입처)별·상품별 마진(판매가 기준/매입가 기준 가산)을 넣으면 주문마다 매입원가가 자동 계산되고, 채널 수수료(기간·결제 조건)·카드 수수료·택배·포장·광고비까지 빼서 예상 영업이익·순이익이 나와요. "
     "실제 정산금액을 넣거나 오픈마켓 정산 엑셀을 올리면 차액·확정 손익이 남고 그 기간이 잠겨요(같은 정산 두 번 막기). 마진을 바꿔도 지난 주문은 그때 값 그대로, 바꾼 기록은 🕘 수정 이력에 남아요.", "plOpen"),
    ("12월 15일 · ⏰ 기준 바꾸기 · 주의 고객 추천 · 📈 월별 보기",
     "반품·교환·불량 판 아래 「⏰ 3일 기준」을 눌러 회수 알림 날 수를 바꿔요. 최근 90일 반품·불량이 2번 이상인 고객은 「⚠ 주의 고객 추천」에 떠서 「주의에 넣기」 한 번으로 주의 고객이 돼요. "
     "「📈 월별 보기」를 누르면 최근 6개월 반품·교환·불량 건수 그래프와 월별 환불이 보여요.", "rxTrendHTML"),
    ("12월 15일 · 환불은 순이익에서 빼기 + ⏰ 회수 3일 넘음",
     "이번 달 반품·교환·불량 환불 합계가 「이번 달」 순이익(추정)에서 자동으로 빠져요(칸 아래 「환불 −금액」 표시). "
     "「회수 중」으로 3일이 넘은 기록은 ⏰ N일째 표시가 뜨고, 「회수 중」 칸에 ⏰ 건수가 보여요.", "rxRefund"),
    ("12월 15일 · 환불 금액 · 📋 안내 문구 · 고객 창 반품 기록",
     "반품·교환·불량을 「완료」로 넘길 때 환불 금액을 적으면 현황판에 「이번 달 환불」 합계가 보여요. 줄의 📋 버튼은 고객에게 보낼 안내 문구를 복사해요(「안내 문구 바꾸기」로 고치기). "
     "👤 고객 창에도 그 고객의 반품·교환·불량 기록과 환불 합계가 보여요.", "rxCustHTML"),
    ("12월 15일 · 반품 등록은 주문 줄 ↩ 버튼으로 + 엑셀 + 불량 많은 상품",
     "주문 리스트 줄마다 「↩」 버튼이 생겼어요. 누르면 그 고객·상품이 채워진 반품·교환·불량 등록 창이 떠요. "
     "「↩ 반품·교환·불량」 판 아래 「📥 엑셀로 받기」로 기록 전체를 내려받고, 불량이 있으면 「🔧 불량 많은 상품」에 상품별 건수가 보여요(누르면 그 상품 기록만).", "data-rxo"),
    ("12월 15일 · ↩ 반품·교환·불량 판 + 컴퓨터 처음 화면 고르기",
     "📊 현황판 아래에 「↩ 반품·교환·불량」 판이 생겼어요. 「+ 등록」으로 종류·고객·상품·메모를 적으면 접수 → 회수 중 → 완료 버튼으로 챙길 수 있고, 이번 달 종류별 건수도 보여요. "
     "컴퓨터는 탭 오른쪽 「컴퓨터는 ✏️ 주문 작업부터 열기」를 켜면 처음부터 주문 작업 화면이 나와요.", "data-rx"),
    ("12월 15일 · 주문 현황 「오늘 | 최근 30일」",
     "「주문 현황」 제목 옆 「오늘 | 최근 30일」 버튼으로 최근 30일 주문서(오늘 들어온 주문·미입금·택배 출고대기·송장 입력·위탁·보관·킵 등)를 한눈에 보고, 칸을 누르면 그 주문만 리스트에 보여요.", "const BOARD_DAYS"),
    ("12월 15일 · 컴퓨터도 첫 화면은 📊 현황판",
     "컴퓨터로 열어도 「📊 현황판」 화면이 먼저 나와요. 위쪽 「📊 현황판 / ✏️ 주문 작업」 버튼으로 바꿔 보세요. "
     "「✏️ 주문 작업」은 예전처럼 주문 입력·주문 리스트 화면이고, 현황판 칸을 누르면 주문 작업 화면으로 넘어가 그 고객만 보여요.", "ckTabs"),
    ("12월 15일 · 입금·카드 버튼 칸 + 그래프·상품 수량은 현황판에",
     "주문 줄의 「입금」·「카드」 버튼도 고객 줄 버튼처럼 칸이 따로 생겼어요(켜지면 연한 초록·파랑). "
     "폰·태블릿 「📊 현황판」에 상품/품목별 수량과 매출 그래프가 함께 나와요(「✏️ 주문 작업」 화면은 주문 입력·리스트만이라 더 가벼워요).", "ckTabs"),
    ("12월 15일 · 📊 주문 현황판 + 폰·태블릿 첫 화면",
     "숫자 카드 아래 「주문 현황」 판이 생겼어요: 오늘 주문 건수·주문 고객 → 미입금·입금 완료·카드 고객 수가 한눈에 보여요. "
     "폰·태블릿으로 열면 「📊 현황판」 화면이 먼저 나오고, 위쪽 「✏️ 주문 작업」을 누르면 예전처럼 주문 입력·주문 리스트 화면으로 가요(당일 숫자는 위에 그대로). "
     "현황판 칸을 누르면 주문 작업 화면의 그 자리(미입금 → 고객별 미입금 표)로 바로 가요.", "function ckBoard(D)"),
    ("12월 15일 · 폰·태블릿 첫 화면은 📊 현황판",
     "폰·태블릿으로 열면 「📊 현황판」(오늘의 집계·이번 달·주문 현황) 화면이 먼저 나와요. 위쪽 「✏️ 주문 작업」 버튼을 누르면 예전처럼 주문 입력·거파·주의·주문 리스트 화면으로 가요(「오늘의 집계」 숫자는 위에 그대로). "
     "현황판의 칸(미입금·택배 등)을 누르면 주문 작업 화면으로 바로 넘어가 그 고객만 보여요.", "ckTabs"),
    ("12월 15일 · 엑셀 도구는 한가할 때 · ⏱ 속도 확인표",
     "로그인 직후 엑셀 도구(약 0.9MB)를 바로 켜던 것을, 파일만 미리 받아 두고 손님 입력이 잠시 없을 때 켜도록 바꿨어요(첫 화면 직후 멈칫 줄임). "
     "또 주소 끝에 #속도 를 붙여 열고 로그인하면 10초 뒤 화면 아래에 「⏱ 속도 확인」 표가 떠요(서버 확인·주문 받기·화면 그리기·멈칫 횟수). 「복사」해서 보내 주시면 느린 곳을 바로 찾아요.", "ohye-speed-probe"),
    ("12월 15일 · 고객 줄 버튼 칸 정리 + 폰 주문 현황 목록",
     "주문 리스트 고객 줄의 버튼(계좌·카드·입금액·안내 / 택배·위탁·바로출고·보관 / 킵·거파)에 모두 칸(테두리)이 생겼어요. "
     "폰·태블릿에서는 들쭉날쭉 3줄이던 버튼이 「결제」·「출고 방법」·「고객 표시」 한 줄씩, 같은 너비 칸으로 반듯하게 놓여요. "
     "폰·태블릿의 「주문 현황」은 2줄 목록(아이콘 · 이름 · 오른쪽 숫자)으로 바뀌어 한눈에 보여요. 누르면 그 고객만 보이는 건 그대로예요.", "🧭 오더혜 현황판"),
    ("12월 15일 · 화면이 깔끔해졌어요",
     "PRO 와 같은 깔끔한 화면이 됐어요: 밝은 화면이 기본(어두운 화면이 좋으면 「화면」/🌙 버튼), 컴퓨터에서는 위쪽 버튼들이 왼쪽 남색 메뉴로, "
     "폰·태블릿에서는 버튼이 같은 종류끼리 묶여 칸으로 보여요(설정·사용법 / 엑셀·백업 / 오더혜 문의·송금). 숫자 카드도 더 읽기 쉬워졌어요. 기능·버튼은 그대로예요.", 'name="ohye-clean" content="basic"'),
    ("12월 15일 · 로그인 직후 버벅임 줄였어요",
     "로그인하면 주문 화면이 뜬 뒤 1~2초 동안 화면이 「툭툭」 끊기던 것을 줄였어요. 예전엔 서버 답이 하나 올 때마다 화면 전체를 다시 그리고, 그때마다 매출 그래프 칸 너비를 다시 재느라 "
     "폰·태블릿이 바빴어요. 이제 그래프 너비는 미리 기억해 두고, 로그인 직후 2.5초 동안 오는 답은 모아서 한 번에 그려요(사람이 누른 건 바로). 화면·데이터는 그대로예요.", "ohye-smooth-start"),
    ("12월 14일 · 화면이 깔끔해졌어요 + 🧭 주문 현황판",
     "밝은 화면이 기본이 되고, 컴퓨터에서는 위쪽 버튼들이 왼쪽 남색 메뉴로 옮겨졌어요(버튼은 그대로). 맨 위에 「오늘의 집계」·「이번 달」 숫자와 "
     "「주문 현황」 판이 생겼어요: ① 입금 확인(미입금·입금 완료·카드) → ② 출고 준비(출고 대기) → ③ 출고 방법(택배·위탁·바로출고·보관) 고객 수가 한눈에 보이고, "
     "칸을 누르면 주문 리스트가 그 고객만 보여요(한 번 더 누르면 전체). 고객 줄 버튼들도 테두리를 없애 조용해졌어요. 어두운 화면이 좋으면 메뉴 「화면」(🌙)을 누르면 돼요.", "🧭 오더혜 현황판"),
    ("12월 11일 · 고객 정산서 카톡 문구는 그날 주문만",
     "당일 주문 화면에서 「고객 정산서」로 고객을 골라 「카톡용 복사」를 누르면 이제 그날 주문만 담겨요(예전엔 그 달 주문이 모두 나왔어요). "
     "엑셀·달러 정산서도 같아요. 제목 옆에 「📅 날짜 주문만」이 보여요. 여러 날 주문을 한꺼번에 보내려면 「전체 날짜」를 켜고 복사하면 돼요.", "const stOrders ="),
    ("12월 9일 · 업데이트 소식 24시간 표시",
     "업데이트가 나오면 24시간 동안 앱을 열 때마다 아래쪽에 「🆕 업데이트」 알림이 뜨고, 위쪽 「사용법」 버튼에 빨간 NEW 표시가 붙어요. "
     "사용법 창도 이 「🆕 업데이트」 탭이 먼저 열려요. ✕를 누르면 이번에만 닫혀요. 24시간이 지나면 알림은 사라지고 이 탭에 기록으로 남아요.", None),
    ("12월 9일 · 로그인이 빨라졌어요",
     "로그인하거나 앱을 다시 열면 주문 화면이 더 빨리 떠요. 가게 확인과 주문·고객 불러오기를 한꺼번에 하고, 주문이 많아도 나눠서 동시에 받아요. "
     "폰 신호가 약할 때 「서버 연결 도구를 불러오지 못했어요」가 뜨던 것도 막았어요. 화면·데이터는 그대로예요.", None),
    ("12월 9일 · 엑셀 도구는 화면이 뜬 뒤에",
     "엑셀 도구는 주문 화면이 뜬 다음에 받아요(그만큼 로그인이 빨라요). 앱을 열자마자 엑셀 버튼을 누르면 「준비하고 있어요」가 뜰 수 있는데 2~3초 뒤 다시 누르면 돼요.", None),
    ("12월 9일 · 새 버전 확인이 가벼워졌어요",
     "새 버전이 나왔는지 볼 때 파일 앞부분만 확인해요. 라방 중 카톡에 다녀올 때마다 쓰던 데이터(약 0.5MB)가 거의 없어졌어요. 새 버전이 나오면 아래쪽에 「새로고침」 알림이 떠요.", "async function verHead("),
    ("12월 9일 · 라방 댓글 바로 연결",
     "댓글 기능을 쓰는 가게는 앱을 열 때 댓글 서버를 미리 깨워 둬요. 「연결」을 누르면 바로 붙어요(예전엔 처음에 30초쯤 걸릴 수 있었어요).", "/health\", { mode: \"no-cors\""),
    ("12월 9일 · 입금 차액 고객 칸",
     "「₩ 입금 차액 고객」 칸이 비어 있어도 다른 칸처럼 「데이터 없음」으로 보여요.", "₩ 입금 차액 고객"),
    ("12월 9일 · 폰·태블릿 입력칸 확대 막기",
     "아이폰·아이패드에서 이름·상품·가격 칸을 눌러도 화면이 저절로 커지지 않아요. 두 손가락으로 크게 보기는 그대로 돼요.", "data-nozoom"),
]
LINE_MARK = "/*ohye-news*/"
BAR_START, BAR_END = "// ohye-news-bar", "// ohye-news-bar-end"


def _bar(title, nid):
    t = json.dumps("🆕 업데이트 · " + title, ensure_ascii=False)
    return (BAR_START + " — 새 업데이트가 있으면 24시간 동안 주문 화면이 뜰 때마다 알려 줘요 (scripts/news.py)\n"
            "(function () {\n"
            "  const ID = \"" + nid + "\", K = \"ohye-news\", DAY = 86400000;\n"
            "  // 이 기기가 이 업데이트를 처음 본 때부터 24시간\n"
            "  let at = 0; try { const v = JSON.parse(localStorage.getItem(K + \"-at\") || \"null\"); if (v && v.id === ID && v.at > 0) at = v.at; else { at = Date.now(); localStorage.setItem(K + \"-at\", JSON.stringify({ id: ID, at })); } } catch (e) {}\n"
            "  const live = () => at > 0 && Date.now() - at < DAY;\n"
            "  window.__ohNewsLive = live;   // 사용법 창: 24시간 동안 「🆕 업데이트」 탭이 먼저\n"
            "  const shut = () => { try { return sessionStorage.getItem(K + \"-x\") === ID; } catch (e) { return false; } };\n"
            "  const close = () => { try { sessionStorage.setItem(K + \"-x\", ID); } catch (e) {} const b = document.getElementById(\"ohNews\"); if (b) b.remove(); };\n"
            "  const badge = () => { const hb = document.getElementById(\"bHelp\"); if (!hb) return; let d = document.getElementById(\"ohNewsDot\");\n"
            "    if (!live()) { if (d) d.remove(); return; }\n"
            "    if (!d) { d = document.createElement(\"b\"); d.id = \"ohNewsDot\"; d.textContent = \"NEW\"; d.style.cssText = \"position:absolute;top:-6px;right:-6px;padding:1px 4px;border-radius:7px;background:#e5484d;color:#fff;font:800 9px/1.2 system-ui,sans-serif;pointer-events:none\"; if (getComputedStyle(hb).position === \"static\") hb.style.position = \"relative\"; hb.appendChild(d); } };\n"
            "  let n = 0; const iv = setInterval(() => {\n"
            "    if (++n > 180 || !live()) { clearInterval(iv); badge(); return; }\n"
            "    const app = document.getElementById(\"app\"); if (!app || app.classList.contains(\"hide\")) return;\n"
            "    clearInterval(iv); badge(); setInterval(badge, 600000);\n"
            "    if (shut() || document.getElementById(\"ohNews\")) return;\n"
            "    const b = document.createElement(\"div\"); b.id = \"ohNews\";\n"
            "    b.style.cssText = \"position:fixed;left:50%;bottom:62px;transform:translateX(-50%);z-index:290;display:flex;align-items:center;gap:8px;max-width:94vw;box-sizing:border-box;padding:9px 10px 9px 14px;border-radius:14px;background:#2b2236;color:#fff;font:600 13px/1.35 Pretendard,system-ui,sans-serif;box-shadow:0 10px 28px rgba(0,0,0,.28)\";\n"
            "    b.innerHTML = `<span style=\"overflow:hidden;text-overflow:ellipsis;white-space:nowrap\"></span><button type=\"button\" data-n=\"go\" style=\"flex:none;border:0;border-radius:9px;padding:6px 10px;background:#e9789a;color:#fff;font-weight:800;cursor:pointer\">자세히</button><button type=\"button\" data-n=\"x\" aria-label=\"닫기\" style=\"flex:none;border:0;background:none;color:#cfc6dc;font-size:16px;cursor:pointer\">✕</button>`;\n"
            "    b.firstChild.textContent = " + t + ";\n"
            "    b.addEventListener(\"click\", (e) => { const x = e.target.closest(\"[data-n]\"); if (!x) return; close(); if (x.dataset.n === \"go\") openHelp(\"news\"); });\n"
            "    document.body.appendChild(b);\n"
            "  }, 1000);\n"
            "})();\n" + BAR_END + "\n")


def news(s):
    if "const HELP = [\n" not in s or "\nboot();\n" not in s or "function openHelp(" not in s:
        return s   # 사용법 창이 없는 파일(가계부 등)은 그대로
    line_re = r"  \{ id: \"news\", tab: \"🆕 업데이트\", steps: (\[.*?\]) \},   " + re.escape(LINE_MARK) + r"\n"
    m = re.search(line_re, s)
    base = re.sub(line_re, "", s, count=1)   # 조건은 소식 줄을 뺀 화면 코드로 봐요
    mine = [[t, d] for t, d, need in NEWS if not need or need in base]
    if m:   # 다른 작업이 넣은 소식은 그대로 두고, 빠진 것만 더해요 (새 것은 앞, 옛것은 뒤)
        have = json.loads(m.group(1)); titles = {x[0] for x in have}
        first = next((i for i, x in enumerate(mine) if x[0] in titles), len(mine))
        items = [x for x in mine[:first] if x[0] not in titles] + have + [x for x in mine[first:] if x[0] not in titles]
    else:
        items = mine
    line = "  { id: \"news\", tab: \"🆕 업데이트\", steps: " + json.dumps(items, ensure_ascii=False) + " },   " + LINE_MARK + "\n"
    if m:
        s = re.sub(line_re, lambda _: line, s, count=1)
    else:
        s = s.replace("const HELP = [\n", "const HELP = [\n" + line, 1)
    # 사용법 창을 「🆕 업데이트」 탭으로 바로 열 수 있게
    s = s.replace('function openHelp() {\n  let cur = "during";',
                  'function openHelp(tab) {\n  let cur = typeof tab === "string" && HELP.some((h) => h.id === tab) ? tab : "during";', 1)
    # 24시간 동안은 사용법 창이 「🆕 업데이트」 탭으로 먼저 열려요
    s = s.replace('HELP.some((h) => h.id === tab) ? tab : "during";',
                  'HELP.some((h) => h.id === tab) ? tab : (window.__ohNewsLive && window.__ohNewsLive() ? "news" : "during");', 1)
    old = re.search(r'const ID = "(\d+)", K = "ohye-news"', s)
    nid = max(NEWS_ID, old.group(1), key=int) if old else NEWS_ID
    bar = _bar(items[0][0], nid)
    if BAR_START in s:
        s = re.sub(re.escape(BAR_START) + r".*?" + re.escape(BAR_END) + r"\n", lambda m: bar, s, count=1, flags=re.S)
    else:
        s = s.replace("\nboot();\n", "\n" + bar + "boot();\n", 1)
    return s


if __name__ == "__main__":
    for f in sys.argv[1:]:
        t = open(f, encoding="utf-8").read()
        n = news(t)
        if n != t:
            open(f, "w", encoding="utf-8").write(n)
            print("업데이트 소식 적용:", f)
