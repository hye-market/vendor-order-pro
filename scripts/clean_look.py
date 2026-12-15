#!/usr/bin/env python3
"""오더혜 PRO 「깔끔한 화면」 (여러 번 돌려도 같은 결과)

  python3 scripts/clean_look.py <파일> [<파일> ...]

혜 요청(2026-12-14): 「지금 오더혜는 전문가스럽지 않고 지저분하고 정신없어 보여 → 판매자센터처럼 깔끔하게」
- 밝은 화면이 기본 (흰 카드 + 연한 회색 바탕). 어둡게 버튼을 눌러 둔 기기는 그대로 어둡게(어두운 화면도 같은 정돈).
- 컴퓨터(넓은 화면): 위쪽 버튼 줄 → 왼쪽 남색 메뉴(아이콘 + 이름). 폰·태블릿은 위쪽 그대로, 테두리 없는 아이콘 버튼.
- 숫자 카드: 작은 회색 제목 + 큰 파란 숫자 (미입금은 빨강, 입금은 초록 그대로).
- 고객별 줄의 버튼(계좌·카드·택배·위탁…): 모든 화면에서 칸(테두리), 켜진 것만 연한 색 바탕.
  폰·태블릿은 결제 / 출고 방법 / 고객 표시 를 한 줄씩 같은 너비 4칸으로 (12-15 혜 요청: 「3줄로 들쭉날쭉」).
- 폰·태블릿 「주문 현황」은 2줄 목록(아이콘 · 이름 · 오른쪽 숫자)으로 (판매자센터 폰 화면처럼).
- 표·입력칸·카드: 둥근 모서리 · 얇은 선 · 넓은 여백으로 통일.
기능·버튼 위치·아이디(id)는 하나도 안 바뀌어요 (모양만). 업체 브랜드 색은 「주문 추가」 같은 큰 버튼에 그대로 써요.
brand_ohye.py 가 틀마다 자동으로 넣어요. PRO = 모양 + 현황판, basics·SIMPLE(기존 3업체 포함) = 모양(밝은 화면·왼쪽 메뉴·버튼 묶음·카드)만.
혜마켓 order 는 이 스크립트를 직접 돌려요.
"""
import re, sys

MARK = 'id="ohye-clean"'
PRO_MARK = 'class="pro">PRO</span></h1>'   # PRO 틀 (현황판까지)
BASIC_MARKS = ('class="ed">BASIC</span></h1>', 'class="ed">SIMPLE</span></h1>')   # basics·SIMPLE (모양만, 2026-12-15 혜 요청)
BASIC_META = '<meta name="ohye-clean" content="basic">'

CSS = r"""
/* ══ 오더혜 깔끔한 화면 (scripts/clean_look.py) ══ */
body.light{--bg:#f3f5f8;--card:#fff;--card2:#f7f8fa;--border:#e5e8ed;--line:#eef0f3;--text:#191f28;--muted:#6b7684;--success:#0f9d6b;--danger:#e5484d;--warn:#c2850c;--shadow:0 1px 2px rgba(16,24,40,.04),0 1px 3px rgba(16,24,40,.03);
  --ck-acc:#2f5bea;--ck-soft:#edf2ff;--ck-hov:#f2f4f7;--ck-nav:#17213a;--ck-nav2:#202c4a;--ck-sub:#8b95a1}
body:not(.light){--bg:#0e131c;--card:#151b26;--card2:#1a2130;--border:#252e3e;--line:#1f2735;--text:#e9edf3;--muted:#8a94a4;--success:#3cc48a;--danger:#ff6b6b;
  --ck-acc:#7c9cff;--ck-soft:rgba(124,156,255,.14);--ck-hov:rgba(255,255,255,.05);--ck-nav:#0a0f18;--ck-nav2:#161e2d;--ck-sub:#7d8796}
body{--r-lg:14px;--r-md:9px;--r-sm:7px;letter-spacing:-.01em}

/* 위쪽 줄: 흰 바탕 · 얇은 선 */
header{background:color-mix(in srgb,var(--card) 94%,transparent);border-bottom:1px solid var(--border);box-shadow:none}
.hbar{padding:10px 12px;min-height:56px}
@media(min-width:640px){.hbar{padding:10px 18px}}
.brand h1{font-size:17px;font-weight:750}
.pro{border-radius:5px;background:var(--ck-acc);color:#fff}
.badge{border-radius:999px;border-color:var(--border);background:var(--card2);padding:3px 9px}
.badge.live{background:color-mix(in srgb,var(--success) 9%,transparent);border-color:transparent}
.badge.local{background:color-mix(in srgb,var(--warn) 10%,transparent);border-color:transparent}

/* 버튼: 얇은 선 · 둥근 모서리 */
.btn{height:34px;border-radius:var(--r-md);border-color:var(--border);background:var(--card);font-weight:600;color:var(--text);box-shadow:none}
.btn:hover{background:var(--ck-hov)}
.btn.sm{height:30px;border-radius:8px}
.btn.ghost{background:transparent}
.hbtns{gap:6px}
.hbtns .btn,.hbtns #bLedger{border:1px solid var(--border);background:var(--card);color:var(--text);box-shadow:0 1px 2px rgba(16,24,40,.05)}
.hbtns .btn:hover,.hbtns #bLedger:hover{background:var(--ck-hov);color:var(--text)}
.hbtns .btn.ask{background:#fee500;color:#191600;border-color:#fee500}
.hbtns .btn.pay{background:#12a36b;color:#fff;border-color:#12a36b}
.hbtns .btn.upg{background:linear-gradient(135deg,#5b4fd6,#9a45d6);color:#fff;border-color:transparent}
.btn.pay .payS{display:none}
@media(max-width:639px){.btn.pay .payL{display:none}.btn.pay .payS{display:inline}}
@media(max-width:1099px){.ck-grp>.btn{flex:none}}
/* 폰·태블릿: 위쪽 버튼은 그림 없이 글씨로만 (혜 요청 12-15 「모바일은 이미지 말고 글씨로」) */
@media(max-width:1099px){
  .hbtns .btn svg,.hbtns .btn i.ic,.hbtns .btn>.always:not(.lbl),.hbtns #bLedger svg{display:none!important}
  .hbtns .btn .lbl,.hbtns #bLedger .lbl{display:inline!important}
  .hbtns .btn,.hbtns #bLedger{width:auto!important;min-width:0;height:32px;padding:0 10px!important;gap:3px;font-size:12.5px;font-weight:650;letter-spacing:-.2px;white-space:nowrap}
  .hbtns .btn.pay .payL{display:none!important}.hbtns .btn.pay .payS{display:inline!important}
  .hbtns .btn.ask .lbl{font-size:0}.hbtns .btn.ask .lbl::after{content:"문의";font-size:12.5px}
  .hbtns .btn.upg .lbl{display:none!important}.hbtns .btn.upg b::after{content:" 안내";font-weight:650}
  #bTheme::after{content:"화면";font-size:12.5px}
  #bMore::after{content:"더보기";font-size:12.5px}
  .ck-grp{gap:3px}
  .ck-tabs .ck-em{display:none}
}
@media(hover:none) and (pointer:coarse){   /* 손가락으로 쓰는 기기(가로로 넓은 태블릿 포함)도 그림 없이 글씨만 */
  .hbtns .btn svg,.hbtns .btn i.ic,.hbtns .btn>.always:not(.lbl),.hbtns #bLedger svg,.ck-tabs .ck-em{display:none!important}
  .hbtns .btn .lbl,.hbtns #bLedger .lbl{display:inline!important}
}
.ck-em{font-style:normal}

/* 카드·제목 */
main{gap:16px}
@media(min-width:640px){main{gap:20px}}
.card{border-radius:var(--r-lg);border-color:var(--border);box-shadow:var(--shadow)}
@media(min-width:640px){.pad{padding:20px 22px}}
.ttl{font-size:16px;font-weight:750;letter-spacing:-.02em}
.ttl::before{display:none}
.notice,.pwwarn{border-radius:12px;box-shadow:var(--shadow)}

/* 숫자 카드: 회색 제목 + 큰 파란 숫자 */
.metric{border-radius:var(--r-lg);border-color:var(--border);box-shadow:var(--shadow)}
@media(min-width:640px){.metric{padding:18px 20px}}
.metric .lab{color:var(--ck-sub);font-weight:600}
.metric .val{color:var(--ck-acc);font-weight:750;letter-spacing:-.03em}
.metric .val.c-primary{color:var(--ck-acc)}
.metric .val.c-success{color:var(--success)}
.metric .val.c-danger{color:var(--danger)}
@media(min-width:640px){.metric .val{font-size:28px;margin-top:6px}}

/* 입력칸 */
.inp{border-radius:var(--r-md);border-color:var(--border);background:var(--card)}
.inp:focus{outline:none;border-color:var(--ck-acc);box-shadow:0 0 0 3px color-mix(in srgb,var(--ck-acc) 16%,transparent)}
.field label{color:var(--ck-sub);font-weight:600}
.payseg,.qb{border-color:var(--border)}
.ofm-foot{border-top-color:var(--line)}

/* 표 */
th{background:var(--card2);color:var(--ck-sub);font-size:12px;font-weight:600;border-bottom:1px solid var(--line)}
td{border-bottom-color:var(--line)!important}
tbody tr:not(.grp):hover td{background:color-mix(in srgb,var(--ck-acc) 3%,transparent)}

/* 고객별 줄: 조용한 글자 버튼, 켜진 것만 연한 색 */
tr.grp td{background:var(--card2)!important;border-bottom:1px solid var(--line)!important;padding:7px 12px 8px!important}
.gname{font-weight:750}
/* 주문 리스트 고객 줄 버튼: 모든 화면에서 칸(테두리) — 혜 요청 12-15 */
.pmb{border:1px solid var(--border);background:var(--card);color:var(--text);border-radius:8px;font-weight:600}
.pmb:hover{background:var(--ck-hov);border-color:color-mix(in srgb,var(--ck-acc) 45%,var(--border))}
.oseg{gap:4px}.oseg .pmb{margin-left:0;border-radius:8px!important}
.gpm .pmb{justify-content:center;gap:4px}
.gsep{background:var(--border)}
.pmb.on,.pmb.tb.on,.pmb.dr.on{background:var(--ck-soft);border-color:color-mix(in srgb,var(--ck-acc) 55%,transparent);color:var(--ck-acc);font-weight:700}
.pmb.kp.on,.pmb.hd.on{background:color-mix(in srgb,#127a66 12%,transparent);border-color:color-mix(in srgb,#127a66 50%,transparent);color:#0f7a65}
.pmb.cs.on{background:color-mix(in srgb,#5b4bc4 12%,transparent);border-color:color-mix(in srgb,#5b4bc4 50%,transparent);color:#5b4bc4}
.pmb.av.on{background:color-mix(in srgb,#e5484d 11%,transparent);border-color:color-mix(in srgb,#e5484d 50%,transparent);color:#d33b40}
.pmb.gg.on{background:color-mix(in srgb,#b5179e 11%,transparent);border-color:color-mix(in srgb,#b5179e 50%,transparent);color:#a3168f}
body:not(.light) .pmb.kp.on,body:not(.light) .pmb.hd.on{color:#5fd0bd}
body:not(.light) .pmb.cs.on{color:#a99cff}
body:not(.light) .pmb.av.on{color:#ff8a8a}
body:not(.light) .pmb.gg.on{color:#f08ad6}
/* 혜마켓 오더: 「주문 현황」 오늘 ↔ 최근 30일 한 판 */
.ck-rng{display:inline-flex;gap:2px;padding:2px;border-radius:9px;background:var(--card2);border:1px solid var(--line);margin-left:4px}
.ck-rng button{font:inherit;font-size:12px;font-weight:650;border:0;border-radius:7px;padding:4px 10px;background:transparent;color:var(--muted);cursor:pointer}
.ck-rng button.on{background:var(--card);color:var(--ck-acc);box-shadow:0 1px 2px rgba(16,24,40,.08)}
.pb-one{grid-template-columns:1fr!important}
/* 주문 줄 입금·카드: 고객 줄 버튼과 같은 칸 모양 (혜 요청 12-15) */
.seg{border:0;background:transparent;gap:6px;overflow:visible;border-radius:0}
.seg .pill{border:1px solid var(--border);border-radius:8px;background:var(--card);color:var(--text);justify-content:center;min-width:78px;font-weight:600}
.seg .pill+.pill{border-left:1px solid var(--border)}
.seg .pill:hover{background:var(--ck-hov)}
.seg .pill.on{background:color-mix(in srgb,var(--success) 12%,transparent);border-color:color-mix(in srgb,var(--success) 55%,transparent);color:var(--success);font-weight:700}
.seg .pill.pcd.on{background:var(--ck-soft);border-color:color-mix(in srgb,var(--ck-acc) 55%,transparent);color:var(--ck-acc)}
/* 폰·태블릿: 결제 / 출고 방법 / 고객 표시 를 한 줄씩, 같은 너비 칸 4개로 반듯하게 */
@media(max-width:1099px){
  .grpin .gpm,.ogrp .gpm{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:6px;width:100%;margin-left:0}
  .gpm>.oseg{display:contents}
  .gpm>.gsep{display:none}
  .gpm .oseg[aria-label="출고 방법"]>.pmb:first-child,.gpm .oseg[aria-label="고객 표시"]>.pmb:first-child{grid-column-start:1}
  .gpm .pmb{height:34px;min-width:0;padding:0 4px;font-size:12.5px;overflow:hidden;text-overflow:ellipsis}
}
.pmb.dep.warn{border-color:color-mix(in srgb,var(--danger) 45%,transparent);background:color-mix(in srgb,var(--danger) 9%,transparent)}
.ssb{border-color:var(--border);border-radius:8px;font-weight:600}
.shsel,.chsel{border-radius:999px}

/* 현황판 (오늘의 집계 · 이번 달 · 주문 현황) */
.ck-sum{display:grid;grid-template-columns:1fr;gap:12px;margin-bottom:12px}
@media(min-width:900px){.ck-sum{grid-template-columns:1fr 1fr;gap:16px;margin-bottom:16px}}
.ck-box,.ck-flow{padding:16px 18px}
@media(min-width:640px){.ck-box,.ck-flow{padding:18px 22px}}
.ck-h{display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:12px}
.ck-t{font-size:16px;font-weight:750;letter-spacing:-.02em}
.ck-h small{color:var(--ck-sub);font-size:12px;font-weight:500}
.ck-chips{margin-left:auto;display:flex;gap:6px;flex-wrap:wrap}
.ck-ks3{display:grid;grid-template-columns:repeat(3,minmax(0,1fr))}
.ck-k{padding:2px 12px;border-left:1px solid var(--line);min-width:0}
.ck-k:first-child{border-left:0;padding-left:0}
.ck-kl{font-size:12.5px;color:var(--ck-sub);font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.ck-kv{font-size:16px;font-weight:750;letter-spacing:-.03em;margin-top:4px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;color:var(--ck-acc)}
@media(min-width:420px){.ck-kv{font-size:18px}}@media(min-width:640px){.ck-kv{font-size:25px}}
@media(max-width:639px){.ck-k{padding:2px 8px}}
.ck-kv.c-success{color:var(--success)}.ck-kv.c-danger{color:var(--danger)}
.ck-ks{font-size:11px;color:var(--ck-sub);margin-top:3px;line-height:1.35}
.ck-box.mo{background:var(--card)}
.ck-steps{display:grid;grid-template-columns:1fr;gap:12px}
@media(min-width:900px){.ck-steps{grid-template-columns:3fr auto 1fr auto 4fr;gap:10px;align-items:stretch}.ck-steps.ck-steps-b{grid-template-columns:2fr auto 3fr}}
#ckBoard{display:block}#ckBoard:empty{display:none}
.ck-g{min-width:0}
.ck-gl{font-size:12px;font-weight:650;color:var(--ck-sub);margin:0 0 8px 2px}
.ck-gi{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:6px}
@media(min-width:900px){.ck-gi{display:flex;gap:8px}.ck-gi>.ck-st{flex:1 1 0}}
.ck-arr{display:none}
@media(min-width:900px){.ck-arr{display:grid;place-items:center;color:var(--border);font-size:26px;padding-top:20px}}
.ck-st{display:flex;align-items:center;gap:8px;min-width:0;font:inherit;text-align:left;cursor:pointer;border:1px solid transparent;border-radius:12px;background:var(--card2);color:var(--text);padding:11px 12px;transition:background .12s,border-color .12s}
@media(min-width:900px){.ck-st{flex-direction:column;align-items:center;justify-content:center;text-align:center;gap:5px;padding:14px 6px 12px}}
.ck-st:hover{background:var(--ck-hov);border-color:var(--border)}
.ck-st.on{border-color:var(--ck-acc);background:var(--ck-soft)}
.ck-st .ic{width:20px;height:20px;color:var(--ck-acc);flex:none}
.ck-st .ck-l{font-size:13px;font-weight:600;color:var(--muted);white-space:nowrap;flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis}
@media(min-width:900px){.ck-st .ck-l{flex:none}}
.ck-st b{font-size:17px;font-weight:750;color:var(--ck-acc);letter-spacing:-.02em;white-space:nowrap}
@media(min-width:900px){.ck-st b{font-size:22px}}
.ck-st b small{font-size:12px;font-weight:600;margin-left:1px;color:var(--ck-sub)}
.ck-st.red .ic,.ck-st.red b{color:var(--danger)}
.ck-st.zero b{color:var(--ck-sub);opacity:.75}
/* 폰·태블릿: 주문 현황을 2줄 목록으로 (아이콘 · 이름 · 오른쪽 숫자) — 혜 요청 12-15 */
@media(max-width:899px){
  .ck-steps{grid-template-columns:repeat(2,minmax(0,1fr));gap:0 20px}
  .ck-g,.ck-gi{display:contents}
  .ck-gl,.ck-arr{display:none}
  .ck-st{background:transparent;border:0;border-bottom:1px solid var(--line);border-radius:0;padding:13px 2px;gap:10px;flex-wrap:wrap}
  .ck-st:hover{background:var(--ck-hov);border-color:var(--line)}
  .ck-st.on{background:var(--ck-soft);border-radius:8px;border-bottom-color:transparent;padding-left:8px;padding-right:8px}
  .ck-st .ck-l{color:var(--text);font-weight:600}
  .ck-st b{font-size:15px}
  .ck-st .ck-sub{flex-basis:100%;padding-left:30px;margin-top:-6px}
}
.ck-sub{font-size:11px;color:var(--success);font-weight:600;white-space:nowrap}

/* 태블릿·폰: 위쪽 버튼을 같은 종류끼리 묶음 (업무 · 돈 · 자료 · 설정 · 오더혜) — 혜 요청 12-14 */
.ck-grp{display:inline-flex;flex-wrap:wrap;align-items:center;gap:4px;padding:3px;border-radius:12px;background:var(--card2);border:1px solid var(--line)}
.ck-grp:not(:has(> :not(.hide))){display:none}
.hbtns:has(.ck-grp){gap:8px;align-items:center}
.ck-grp .btn,.ck-grp #bLedger{box-shadow:none}
.ck-grp.g-oh{background:transparent;border-color:transparent;padding:0}
/* 폰·태블릿·컴퓨터: 첫 화면 = 📊 현황판, 「✏️ 주문 작업」 = 예전 작업 화면 (혜 요청 12-15, 컴퓨터도) */
@media all{
  .ck-tabs{display:flex;gap:6px;padding-top:0;padding-bottom:10px}
  .ck-tabs button{flex:1;height:42px;border-radius:11px;border:1px solid var(--border);background:var(--card2);font:inherit;font-size:14px;font-weight:700;color:var(--muted);cursor:pointer}
  .ck-tabs button.on{background:var(--ck-acc);border-color:var(--ck-acc);color:#fff;box-shadow:0 2px 6px color-mix(in srgb,var(--ck-acc) 30%,transparent)}
  body.ck-home main>:not(#metrics):not(#ckBoard):not(#ckRx):not(.notice):not(#productPanel):not(#chartPanel):not(.chgrid){display:none!important}
  body.ck-home .chgrid>:not(.chcol):not(#chartPanel),body.ck-home .chcol>:not(#chartPanel){display:none!important}
  body.ck-home .chgrid{display:block!important}
  body.ck-work #productPanel,body.ck-work #chartPanel,body.ck-work #ckRx{display:none!important}
  .ck-start{display:none}
  body.ck-work #metrics>:not(.ck-sum):not(.metrics),body.ck-work #ckBoard,body.ck-work #metrics .metric.mo{display:none!important}
  #tableCard,#panels3>section,#panels3 .stack>section{scroll-margin-top:calc(var(--ck-hh,190px) + 8px)}
  body.ck-work #metrics .ck-sum{margin-bottom:0}
}
@media(max-width:1099px){body.ck-work #metrics .ck-sum>.mo{display:none!important}}
@media(min-width:1100px){.ck-tabs{padding-top:2px;align-items:center}.ck-start{display:inline-flex;align-items:center;gap:6px;margin-left:auto;font-size:12.5px;color:var(--muted);cursor:pointer;user-select:none}.ck-start input{width:15px;height:15px;accent-color:var(--ck-acc)}.ck-tabs button{flex:0 0 auto;min-width:170px;padding:0 22px;height:40px}}
/* 컴퓨터: 왼쪽 남색 메뉴 */
@media(min-width:1100px){
  .ck-grp,.ck-grp.g-oh{display:contents}
  body{padding-left:88px}
  header{backdrop-filter:none;-webkit-backdrop-filter:none;background:var(--card)}
  .hbtns{position:fixed;left:0;top:0;bottom:0;width:88px;z-index:60;flex-direction:column;flex-wrap:nowrap;gap:2px;padding:14px 8px;background:var(--ck-nav);overflow-y:auto;scrollbar-width:none}
  .hbtns::-webkit-scrollbar{display:none}
  .hbtns .btn,.hbtns .btn.pay,.hbtns .btn.ask,.hbtns .btn.upg,.hbtns #bLedger{flex-direction:column;height:auto;min-height:56px;width:100%;padding:8px 2px;gap:5px;border:0;border-radius:10px;background:transparent;color:rgba(255,255,255,.66);font-size:11.5px;font-weight:600;line-height:1.2;text-align:center;white-space:normal;flex:none}
  .hbtns .btn svg{width:20px;height:20px;margin:0}
  .hbtns .btn .lbl,.hbtns .btn.pay .payS{display:inline!important}
  .hbtns .btn.pay .payL{display:none!important}
  .hbtns .btn:hover,.hbtns #bLedger:hover{background:var(--ck-nav2);color:#fff;filter:none}
  .hbtns .btn.ask{order:98;margin-top:auto;color:#fee500}
  .hbtns .btn.pay{order:99;color:#3fd69a}
  .hbtns .btn.upg{order:97;margin-top:auto;color:#c9b8ff}.hbtns .btn.upg~.btn.ask{margin-top:0}
  .hbtns .btn.upg b{font-size:11.5px}
  .hbtns .btn.ask .lbl{font-size:0}.hbtns .btn.ask .lbl::after{content:"문의";font-size:11.5px}
  #bTheme::after{content:"화면";font-size:11.5px}
  .hbtns .btn .bdg,.hbtns .btn .nb{right:10px}
}
"""
OLD_JS = re.compile(r'  setHTML\(\$\("#metrics"\), shipBar \+ `<div class="metrics m6">\n.*?</div>`\);\n', re.S)
BOARD_JS = r"""  { // 🧭 오더혜 현황판 (scripts/clean_look.py) — 오늘의 집계 · 이번 달 · 주문 현황(누르면 그 고객만 보기)
    const pv = S.payFilter, cs = new Map(); void shipBar;
    od.forEach((o) => { const r = cs.get(o.customerName) || (cs.set(o.customerName, { u: 0, c: 0 }), cs.get(o.customerName)); if (!o.isPaid && !o.isCard) r.u = 1; else if (o.isCard) r.c = 1; });
    let nU = 0, nP = 0, nC = 0; cs.forEach((r) => { if (r.u) nU++; else if (r.c) nC++; else nP++; });
    const cell = (v, ic, lab, n, cls = "", sub = "") => `<button type="button" class="ck-st${cls}${n ? "" : " zero"}${pv === v ? " on" : ""}" data-act="shipfilter" data-v="${v}" title="${lab} 고객만 주문 리스트에 보기 (한 번 더 누르면 전체)"><i class="ic ${ic}"></i><span class="ck-l">${lab}</span><b>${n}<small>명</small></b>${sub}</button>`;
    const stat = (lab, val, cls, sub = "", tip = "") => `<div class="ck-k"${tip ? ` title="${esc(tip)}" style="cursor:help"` : ""}><div class="ck-kl">${lab}</div><div class="ck-kv ${cls}">${won(val)}</div>${fxOn() ? `<div class="ck-ks usd">≈ ${usd(val)}</div>` : ""}${sub ? `<div class="ck-ks">${sub}</div>` : ""}</div>`;
    const chips = gChip + kChip + dChip, ym = new Date();
    setHTML($("#metrics"), `<div class="ck-sum"><div class="card ck-box"><div class="ck-h"><span class="ck-t">오늘의 집계</span><small>${esc(S.dateFilter)}</small></div><div class="ck-ks3">${stat("판매총액", m.dTotal, "c-primary")}${stat("입금액", m.dPaid, "c-success")}${stat("미입금", m.dUnpaid, "c-danger")}</div></div>`
      + `<div class="card ck-box mo"><div class="ck-h"><span class="ck-t">이번 달</span><small>${ym.getFullYear()}년 ${ym.getMonth() + 1}월</small></div><div class="ck-ks3">${stat("판매총액", m.mTotal, "c-primary")}${stat("순매출(입금)", m.mPaid, "c-success")}${stat("순이익(추정)", m.mProfit, "c-primary", pSub, pTip)}</div></div></div>`
      + `<div class="card ck-flow"><div class="ck-h"><span class="ck-t">주문 현황</span><small>${esc(S.dateFilter)} · 고객 ${cs.size}명</small>${chips ? `<span class="ck-chips">${chips}</span>` : ""}</div><div class="ck-steps">`
      + `<div class="ck-g"><div class="ck-gl">① 입금 확인</div><div class="ck-gi">${cell("unpaid", "ic-receipt", "미입금", nU, nU ? " red" : "")}${cell("paid", "ic-check", "입금 완료", nP)}${cell("card", "ic-card", "카드", nC)}</div></div><div class="ck-arr">›</div>`
      + `<div class="ck-g"><div class="ck-gl">② 출고 준비</div><div class="ck-gi">${cell("ready", "ic-checksq", "출고 대기", nP + nC)}</div></div><div class="ck-arr">›</div>`
      + `<div class="ck-g"><div class="ck-gl">③ 출고 방법</div><div class="ck-gi">${cell("parcel", "ic-truck", "택배", os[0].size, "", isToday && os[0].size ? `<small class="ck-sub">송장✓ ${inv}</small>` : "")}${cell("consign", "ic-consign", "위탁", os[1].size)}${cell("direct", "ic-direct", "바로출고", os[2].size)}${cell("hold", "ic-box", "보관", os[3].size)}</div></div>`
      + `</div></div>`);
  }
"""
HELP = ('    ["🧭 현황판", "맨 위 「오늘의 집계」는 보고 있는 날짜의 판매총액·입금액·미입금, 「이번 달」은 이번 달 판매총액·순매출(입금)·순이익(추정)이에요. '
        '「주문 현황」은 보고 있는 날짜의 고객 수를 단계별로 보여 줘요: ① 입금 확인(미입금·입금 완료·카드) → ② 출고 준비(입금·카드가 끝나 보낼 수 있는 고객) → '
        '③ 출고 방법(택배·위탁·바로출고·보관, 택배는 오늘이면 송장✓ 수도). 칸을 누르면 아래 주문 리스트가 그 고객만 보이고, 같은 칸을 한 번 더 누르면 전체로 돌아와요. '
        '킵 기한·입금 차액이 있으면 「주문 현황」 제목 오른쪽에 버튼으로 떠요. 컴퓨터에서는 왼쪽 남색 메뉴에 사용법·백업·엑셀·설정 등이 모여 있고, 「화면」을 누르면 밝게/어둡게가 바뀌어요. '
        '폰·태블릿·컴퓨터 모두 처음 열면 「📊 현황판」 화면이 먼저 나와요(컴퓨터는 탭 오른쪽 「컴퓨터는 ✏️ 주문 작업부터 열기」를 켜면 주문 작업부터). 위쪽 「✏️ 주문 작업」을 누르면 주문 입력·거파·주의·주문 리스트 화면으로 가요(맨 위 「오늘의 집계」는 그대로 보여요). 현황판의 칸을 누르면 주문 작업 화면으로 넘어가 그 고객만 보여요. 「주문 현황」 제목 옆 「오늘 | 최근 30일」로 최근 30일 주문서(미입금·출고대기·송장·킵 등)도 한눈에 봐요. 현황판 아래 「↩ 반품·교환·불량」에서 「+ 등록」으로 종류·고객·상품·메모를 적으면 접수 → 회수 중 → 완료 버튼으로 챙겨요(이번 달 종류별 건수도 보여요). 주문 리스트 줄의 「↩」 버튼을 누르면 그 고객·상품이 채워진 등록 창이 떠요. 「📥 엑셀로 받기」로 기록을 내려받고, 「🔧 불량 많은 상품」에서 상품별 불량 건수를 봐요."],\n')
STYLE = '<style ' + MARK + '>' + CSS.strip() + '\n</style>'
OLD = re.compile(r'<style ' + MARK + r'>.*?</style>', re.S)


BASIC_BOARD_JS = r"""function ckBoard(D) { // 📊 basics·SIMPLE 현황판 (scripts/clean_look.py) — 누르면 「주문 작업」 화면의 그 칸으로
  const cs = new Map(); D.daily.forEach((o) => { const r = cs.get(o.customerName) || (cs.set(o.customerName, { u: 0, c: 0 }), cs.get(o.customerName)); if (!o.isPaid && !o.isCard) r.u = 1; else if (o.isCard) r.c = 1; });
  let nU = 0, nP = 0, nC = 0; cs.forEach((r) => { if (r.u) nU++; else if (r.c) nC++; else nP++; });
  const cell = (to, ic, lab, n, unit, cls = "") => `<button type="button" class="ck-st${cls}${n ? "" : " zero"}" data-ckto="${to}" title="${lab} — 누르면 주문 작업 화면에서 보여요"><i class="ic ${ic}"></i><span class="ck-l">${lab}</span><b>${n}<small>${unit}</small></b></button>`;
  setHTML($("#ckBoard"), `<div class="card ck-flow"><div class="ck-h"><span class="ck-t">주문 현황</span><small>${esc(S.dateFilter)} · 고객 ${cs.size}명</small></div><div class="ck-steps ck-steps-b">`
    + `<div class="ck-g"><div class="ck-gl">① 오늘 주문</div><div class="ck-gi">${cell("list", "ic-receipt", "주문", D.daily.length, "건")}${cell("buy", "ic-user", "주문 고객", cs.size, "명")}</div></div><div class="ck-arr">›</div>`
    + `<div class="ck-g"><div class="ck-gl">② 입금 확인</div><div class="ck-gi">${cell("unpaid", "ic-warn", "미입금", nU, "명", nU ? " red" : "")}${cell("buy", "ic-check", "입금 완료", nP, "명")}${cell("buy", "ic-card", "카드", nC, "명")}</div></div>`
    + `</div></div>`);
}
"""

BASIC_HELP = ('    ["📊 현황판", "맨 위 숫자 카드 아래 「주문 현황」은 보고 있는 날짜의 주문 건수·주문 고객, 미입금·입금 완료·카드 고객 수예요. '
              '폰·태블릿·컴퓨터 모두 처음 열면 「📊 현황판」 화면(숫자 카드 + 주문 현황 + ↩ 반품·교환·불량)이 먼저 나오고, 위쪽 「✏️ 주문 작업」을 누르면 주문 입력·주문 리스트·고객별 표 화면으로 가요(당일 숫자 카드는 위에 그대로). '
              '현황판 칸을 누르면 주문 작업 화면의 그 자리(미입금 → 고객별 미입금 표, 주문 → 주문 리스트)로 바로 가요. 「↩ 반품·교환·불량」은 「+ 등록」(또는 주문 리스트 줄의 「↩」)으로 적고 접수 → 회수 중 → 완료 버튼으로 챙겨요. 「📥 엑셀로 받기」·「🔧 불량 많은 상품」도 있어요."],\n')

GRP_JS = ('<script data-ck-grp>(function(){var h=document.querySelector("header .hbtns");if(!h||h.querySelector(".ck-grp"))return;'
          'var G=[["g-work","bParcel bCrm bAi bPl bCmt bMall bLbl"],["g-money","bLedger bBooks"],["g-data","bExcel bImport bBackup bMonth bSales bReset"],'
          '["g-set","bHelp bTheme bSettings bPw bLogout bMore"],["g-oh","bAsk bPay bUpg"]];'
          'G.forEach(function(g){var w=document.createElement("span");w.className="ck-grp "+g[0];'
          'g[1].split(" ").forEach(function(id){var b=document.getElementById(id);if(b&&b.parentNode===h)w.appendChild(b)});if(w.children.length)h.appendChild(w)})})()')
TABS_JS = (  # 폰·태블릿·컴퓨터 첫 화면 = 현황판, 「주문 작업」을 누르면 예전 작업 화면 (혜 요청 12-15). PRO 현황판(#metrics 안 .ck-sum)이 있을 때만
          ';(function(){var hd=document.querySelector("header"),B=document.body;if(!hd||document.getElementById("ckTabs"))return;'
          'var t=document.createElement("div");t.id="ckTabs";t.className="container ck-tabs";t.setAttribute("role","tablist");'
          't.innerHTML=\'<button type="button" data-ckv="home" role="tab"><i class="ck-em">📊 </i>현황판</button><button type="button" data-ckv="work" role="tab"><i class="ck-em">✏️ </i>주문 작업</button><label class="ck-start" title="이 컴퓨터에서 앱을 처음 열 때 어느 화면부터 볼지 (폰·태블릿은 늘 현황판부터)"><input type="checkbox"> 컴퓨터는 ✏️ 주문 작업부터 열기</label>\';hd.appendChild(t);var ps=t.querySelector(".ck-start input");try{ps.checked=localStorage.getItem("ck-pc-start")==="work"}catch(e){}ps.addEventListener("change",function(){try{localStorage.setItem("ck-pc-start",ps.checked?"work":"home")}catch(e){}});'
          'var go=function(v,top){B.classList.toggle("ck-home",v==="home");B.classList.toggle("ck-work",v!=="home");'
          't.querySelectorAll("button").forEach(function(b){var on=b.dataset.ckv===v;b.classList.toggle("on",on);b.setAttribute("aria-selected",on)});'
          'try{sessionStorage.setItem("ck-view",v)}catch(e){}if(top!==false)window.scrollTo(0,0)};'
          'var hh=function(){document.documentElement.style.setProperty("--ck-hh",hd.offsetHeight+"px")};hh();window.addEventListener("resize",hh);'
          'var v0="home";try{v0=sessionStorage.getItem("ck-view")||(window.matchMedia("(min-width:1100px)").matches&&localStorage.getItem("ck-pc-start")==="work"?"work":"home")}catch(e){}go(v0,false);'
          't.addEventListener("click",function(e){var b=e.target.closest("button[data-ckv]");if(b)go(b.dataset.ckv)});'
          
          'var to=function(k){if(k==="list")return document.getElementById("tableCard");var p=document.getElementById("panels3");if(!p)return null;var x=[].slice.call(p.querySelectorAll("section"));'
          'return k==="unpaid"?(x.filter(function(z){return /고객별 미입금/.test(z.textContent)})[0]||x[0]):x[0]};'
          'document.addEventListener("click",function(e){var k=e.target.closest("[data-ckto]");if(k){go("work",false);setTimeout(function(){var c=to(k.dataset.ckto);if(c)c.scrollIntoView({block:"start"})},30);return}'
          'if(!B.classList.contains("ck-home"))return;var b=e.target.closest("#metrics [data-act]");if(!b||b.dataset.act==="ckrange")return;'
          'setTimeout(function(){go("work",false);var c=document.getElementById("tableCard");if(c)c.scrollIntoView({block:"start"});else window.scrollTo(0,0)},0)});'
          'window.ckGo=go})()')
GRP_OLD = re.compile(r'<script data-ck-grp>.*?</script>')


def cleanlook(s):
    if 'class="hbtns"' not in s:
        return s
    pro = PRO_MARK in s
    if not pro and not any(m in s for m in BASIC_MARKS):
        return s
    s = s.replace('lsGet("lo-theme", "dark") === "light"', 'lsGet("lo-theme", "light") === "light"')   # 처음 여는 기기는 밝은 화면
    s = s.replace('<meta name="theme-color" content="#11151b">', '<meta name="theme-color" content="#ffffff">')
    if not pro and BASIC_META not in s:   # basics·SIMPLE 표시 (업데이트 소식이 이걸 보고 들어가요)
        s = s.replace('<meta name="viewport"', BASIC_META + '\n<meta name="viewport"', 1)
    if pro and "🧭 오더혜 현황판" not in s:
        n = OLD_JS.subn(lambda m: BOARD_JS, s, count=1)
        if not n[1]:
            raise SystemExit("clean_look: 숫자 카드 그리는 줄을 못 찾았어요 (renderMetrics 가 바뀜)")
        s = n[0]
    # 혜 요청(12-14): 주문 입력 고객명·상품/품목 자동완성(아래로 뜨는 목록·브라우저 기억) 없애기
    s = s.replace('id="fName" placeholder="이름" list="custList" enterkeyhint', 'id="fName" placeholder="이름" autocomplete="off" enterkeyhint')
    s = s.replace('id="fProd" placeholder="상품명·번호" list="prodList" autocomplete="off"', 'id="fProd" placeholder="상품명·번호" autocomplete="off"')
    if '["🧭 현황판"' in s:   # 사용법 한 줄 (새 설명으로 바꾸기)
        s = re.sub(r'    \["🧭 현황판", .*?"\],\n', lambda m: HELP, s, count=1)
    elif '    ["출고 방법", ' in s:
        s = s.replace('    ["출고 방법", ', HELP + '    ["출고 방법", ', 1)
    if not pro and "function ckBoard(D)" not in s and "function renderMetrics(D) {" in s and "renderMetrics(D); renderFormMeta();" in s:   # basics·SIMPLE 현황판
        s = s.replace('<section id="metrics"></section>', '<section id="metrics"></section>\n  <section id="ckBoard"></section>', 1)
        s = s.replace("renderMetrics(D); renderFormMeta();", "renderMetrics(D); ckBoard(D); renderFormMeta();", 1)
        s = s.replace("function renderMetrics(D) {", BASIC_BOARD_JS + "function renderMetrics(D) {", 1)
    if not pro and "function ckBoard(D)" in s and '["📊 현황판"' not in s:
        s = s.replace('    ["날짜 확인", ', BASIC_HELP + '    ["날짜 확인", ', 1)
    js = GRP_JS + (TABS_JS if (pro or "function ckBoard(D)" in s) else "") + "</script>"   # 폰·태블릿 현황판 탭 (현황판이 있을 때)
    if "data-ck-grp" in s:   # 위쪽 버튼 묶음 (header 바로 뒤에서 한 번)
        s = GRP_OLD.sub(lambda m: js, s, count=1)
    else:
        i = s.find("</header>")
        if i > -1:
            s = s[:i + 9] + "\n" + js + s[i + 9:]
    if MARK in s:
        return OLD.sub(lambda m: STYLE, s, count=1)
    i = s.find("</head>")   # 첫 </head> (화면 코드 안 인쇄용 문자열의 </head> 말고)
    return s if i < 0 else s[:i] + STYLE + "\n" + s[i:]


if __name__ == "__main__":
    for f in sys.argv[1:]:
        t = open(f, encoding="utf-8").read()
        n = cleanlook(t)
        if n != t:
            open(f, "w", encoding="utf-8").write(n)
            print("깔끔한 화면 적용:", f)
