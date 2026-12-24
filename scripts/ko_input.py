#!/usr/bin/env python3
"""가 입력칸 기본 입력을 한글로 (혜 요청 2026-12-24) — 여러 번 돌려도 같은 결과

  python3 scripts/ko_input.py <파일> [<파일> ...]      # 혜마켓 오더(../order/index.html)는 직접

- 컴퓨터 자판이 영문이어도 입력칸에 치면 한글로 들어가요 (dkssud → 안녕). 코드는 scripts/ko_input.js 한 곳
- 빼는 칸: 아이디·비밀번호·숫자·전화·이메일·링크 주소. 칸 하나만 빼려면 그 칸에 data-koi="off"
- 폰·태블릿 화면 자판은 웹에서 언어를 정할 수 없어 적용되지 않아요 (마지막에 쓴 자판이 그대로 떠요)
- 관리(admin.html)·송금링크·판매 안내 신청서·앱 입구(app/index.html)는 이 스크립트를 직접 돌려요 (관리 장부는 build_hub_apps.py 가 자동)
- 화면 전용(서버·저장 변경 없음). brand_ohye.py 가 틀마다 자동으로 넣어요. 시험: scripts/smoke_test_ko.py
"""
import os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
OLD = re.compile(r"<script data-koi-js>.*?</script>\n", re.S)
VIEWPORT = re.compile(r'<meta name="viewport"[^>]*>\n?')
HELP = ('  { id: "koi", tab: "한글 입력", steps: [\n'
        '    ["입력칸은 처음부터 한글", "컴퓨터 자판이 영문(A)이어도 이름·상품·메모·검색 칸에 치면 한글로 들어가요(dkssud → 안녕). 아이디·비밀번호·숫자·전화·링크 주소 칸은 영문·숫자 그대로예요."],\n'
        '    ["「한 | 영」 표시", "「주문 입력」 제목 줄에 「한 | 영」이 늘 보여요. 「한」이 진하면 한글이 기본이고, 누르면 이 컴퓨터의 기본을 영어로 바꾸거나 되돌려요. 칸을 누르면 칸 위에도 작은 「한 | 영」이 떠서 그 칸만 바꿀 수 있어요."],\n'
        '    ["한/영 키로 바꾸기", "칸에서 한/영 키를 누를 때마다 한글 ↔ 영어가 바뀌고, 칸 위 「한 | 영」에 지금 상태가 진하게 보여요. 이미 친 글자는 그대로예요. 다음 칸으로 가면 다시 한글부터예요."],\n'
        '    ["방금 친 낱말까지 영어로", "한글로 잘못 들어갔으면 F2 키나 칸 위 「한 | 영」을 누르세요. 방금 친 낱말이 영어로 바뀌고 그 칸은 계속 영어예요. XL·FREE 처럼 대문자 두 글자 이상은 그냥 쳐도 영어예요."],\n'
        '    ["사이즈·상품 코드", "사이즈 칸의 s·m·l·xl·free 와 상품 코드 a1·b12 는 그냥 쳐도 영어로 들어가요. @아이디처럼 @ 뒤에 쓰는 글자도 영어예요."],\n'
        '    ["폰·태블릿", "화면 자판은 앱이 언어를 정할 수 없어서 마지막에 쓰던 자판이 떠요. 지구본(🌐)이나 한/영으로 한 번 한글로 바꿔 두면 계속 한글로 떠요."]\n'
        '  ] },\n')


def apply(s):
    if "<input" not in s and "<textarea" not in s and "data-page=\"main\"" not in s:
        return s
    js = open(os.path.join(HERE, "ko_input.js"), encoding="utf-8").read().strip()
    tag = "<script data-koi-js>" + js + "</script>\n"
    s = OLD.sub("", s, count=1)
    if not VIEWPORT.search(s):
        raise SystemExit("ko_input: 넣을 자리(viewport 줄)를 못 찾았어요")
    s = VIEWPORT.sub(lambda m: m.group(0).rstrip("\n") + "\n" + tag, s, count=1)
    s = re.sub(r'  \{ id: "koi", tab: "한글 입력", steps: \[\n.*?\n  \] \},\n', "", s, count=1, flags=re.S)
    a = '  { id: "during", tab: "라방 중", steps: ['
    if s.count(a) == 1:
        s = s.replace(a, HELP + a, 1)
    return s


if __name__ == "__main__":
    for f in sys.argv[1:]:
        t = open(f, encoding="utf-8").read()
        n = apply(t)
        if n != t:
            open(f, "w", encoding="utf-8").write(n)
        print("한글 기본 입력:" if n != t else "그대로:", f)
