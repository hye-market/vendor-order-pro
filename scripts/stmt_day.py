#!/usr/bin/env python3
"""고객 정산서(카톡용 복사·엑셀·달러 정산서)를 보고 있는 날짜만으로 (2026-12-11 혜 요청)

예전: 당일 화면에서 고객을 골라 「카톡용 복사」를 누르면 그 달 주문이 모두 나왔어요.
지금: 당일 화면이면 그날 주문만, 「전체 날짜」를 켜면 전체 주문이 나와요.

쓰는 법:  python3 scripts/stmt_day.py <index.html> [<index.html> ...]
order(PRO 원본)·template(PRO 틀)·demo-basics(basics 원본) 모두 같은 코드라 같이 고쳐요.
두 번 돌려도 같아요(이미 고친 파일은 건너뜀).
"""
import sys
from pathlib import Path

MARK = "const stOrders ="
HELPER = (
    "// 고객 정산서: 당일 화면이면 그날 주문만, 「전체 날짜」면 전체 (카톡 복사·엑셀·달러 정산서 모두 같은 범위)\n"
    "const stOrders = () => (S.showAll || !S.dateFilter ? S.orders : S.orders.filter((o) => o.date === S.dateFilter));\n"
    "const stScope = () => (S.showAll || !S.dateFilter ? \"전체 날짜\" : S.dateFilter);\n"
)
OLD_LIST = "S.orders.filter((o) => o.customerName === {n}).sort((a, b) => cmp(a.date, b.date));"
NEW_LIST = "stOrders().filter((o) => o.customerName === {n}).sort((a, b) => cmp(a.date, b.date));"

REPL = [
    # 달러 정산서
    ("function stInvoice(name) {\n  const list = " + OLD_LIST.format(n="name"),
     HELPER + "function stInvoice(name) {\n  const list = " + NEW_LIST.format(n="name")),
    ("lines = [`[INVOICE] ${name}`, `${S.config.storeName || \"LIVE\"} · ${toFull(new Date())}`",
     "lines = [`[INVOICE] ${name}`, `${S.config.storeName || \"LIVE\"} · ${S.showAll || !S.dateFilter ? toFull(new Date()) : \"Order date \" + S.dateFilter}`"),
    # 고객 고르기 목록 = 보고 있는 날짜의 고객
    ("function renderStatement() {\n  const customers = [...new Set(S.orders.map((o) => o.customerName))].sort(cmp);",
     "function renderStatement() {\n  const customers = [...new Set(stOrders().map((o) => o.customerName))].sort(cmp);"),
    ('<h2 class="ttl" style="margin-right:6px">고객 정산서</h2>',
     '<h2 class="ttl" style="margin-right:6px">고객 정산서</h2><span class="muted" style="font-size:12px;margin-right:4px" title="당일 화면이면 그날 주문만 — 「전체 날짜」를 켜면 전체 주문">📅 ${esc(stScope())}${S.showAll || !S.dateFilter ? "" : " 주문만"}</span>'),
    # 엑셀·카톡용 복사
    ('act === "stexcel") {\n      const list = ' + OLD_LIST.format(n="S.statementCustomer"),
     'act === "stexcel") {\n      const list = ' + NEW_LIST.format(n="S.statementCustomer")),
    ("saveWorkbook(ordersWorkbook(list, S.statementCustomer, isAbroad(S.statementCustomer)), `${S.statementCustomer}_주문내역.xlsx`);",
     "saveWorkbook(ordersWorkbook(list, S.statementCustomer, isAbroad(S.statementCustomer)), `${S.statementCustomer}_${S.showAll || !S.dateFilter ? \"\" : S.dateFilter + \"_\"}주문내역.xlsx`);"),
    ('act === "stcopy") {\n      const list = ' + OLD_LIST.format(n="S.statementCustomer"),
     'act === "stcopy") {\n      const list = ' + NEW_LIST.format(n="S.statementCustomer")),
    ("const lines = [`[${S.statementCustomer}] 정산서`, `${S.config.storeName || \"LIVE\"} LIVE ORDER`, \"\",",
     "const lines = [`[${S.statementCustomer}] 정산서${S.showAll || !S.dateFilter ? \"\" : ` (${S.dateFilter})`}`, `${S.config.storeName || \"LIVE\"} LIVE ORDER`, \"\","),
    # 사용법
    ('["정산서 보내기", "「고객 정산서」에서 고객을 골라 「카톡용 복사」나 「엑셀」로 보내요."],',
     '["정산서 보내기", "「고객 정산서」에서 고객을 골라 「카톡용 복사」나 「엑셀」로 보내요. 당일 화면에서는 그날 주문만 담겨요(제목 옆 「📅 날짜 주문만」). 여러 날 주문을 한꺼번에 보내려면 「전체 날짜」를 켜고 복사해요."],'),
]


def patch(path: Path) -> str:
    s = path.read_text(encoding="utf-8")
    if MARK in s:
        old, new = REPL[-1]
        if old in s:  # 사용법만 늦게 추가된 파일
            path.write_text(s.replace(old, new), encoding="utf-8")
            return "사용법만 적용"
        return "이미 적용됨"
    for old, new in REPL:
        n = s.count(old)
        if n != 1:
            raise SystemExit(f"{path}: 고칠 곳을 못 찾음({n}곳): {old[:70]!r}")
        s = s.replace(old, new)
    path.write_text(s, encoding="utf-8")
    return "적용"


if __name__ == "__main__":
    for a in sys.argv[1:] or ["template/index.html", "demo-basics/index.html"]:
        print(a, patch(Path(a)))
