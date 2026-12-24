#!/usr/bin/env python3
"""⚡ 주문 표가 「보이는 줄만」 그리는지 시험 (가짜 서버, 오늘 주문 240건) — scripts/fast_table.py
사용: python3 scripts/smoke_test_fast.py <npm 자료 폴더> <화면 폴더> [<화면 폴더> ...]     (혜마켓 오더는 ../order)
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(HERE, "smoke_test_unit.py"), encoding="utf-8").read().split("with sync_playwright()")[0])   # lib · row · chk 같이 써요
SEE = """()=>{const w=document.querySelector('#tableWrap'),all=[...w.querySelectorAll('tbody>tr,.ocard,.ogrp')],skip=all.filter(r=>{const c=r.querySelector('button,input,b');return c&&!c.checkVisibility({contentVisibilityAuto:true})}).length;
 const box=(r)=>r?[...r.children].map(c=>Math.round(c.getBoundingClientRect().left)):[];const th=box(w.querySelector('thead tr')),td=box(w.querySelector('tbody tr:not(.grp)'));
 const cut=[...w.querySelectorAll('tbody>tr:not(.grp)>td')].slice(0,150).filter(c=>c.scrollWidth>c.clientWidth+1).map(c=>c.innerText.slice(0,20));
 return {n:all.length,skip,same:JSON.stringify(th)===JSON.stringify(td),cut,over:document.documentElement.scrollWidth-innerWidth}}"""
with sync_playwright() as p:
    b = p.chromium.launch()
    for app in APPS:
        for w in (1366, 900, 390):
            g, ed, router = lib(app); DB = g["DB"]; T = f"[{ed} {w}px]"
            DB["orders"][:] = [row(i, "이름이 아주아주 긴 고객님" if i == 1 else f"고객{i // 2:03d}", "길고 긴 겨울 기모 꽈배기 니트 원피스 세트" if i == 1 else f"상품{i % 30}", 1, 1250000 if i == 1 else 12000, True, unit="세트" if i == 1 else "개") for i in range(1, 241)]
            ctx = b.new_context(viewport={"width": w, "height": 900}, service_workers="block"); pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e))); ctx.route("**/*", router)
            pg.goto(g["ORIGIN"]); pg.wait_for_selector("#lgForm", state="visible"); pg.wait_for_timeout(300)
            pg.fill("#lgId", "boss"); pg.fill("#lgPw", "1234"); pg.click("#lgBtn")
            pg.wait_for_selector("#app:not(.hide)", timeout=15000); pg.wait_for_timeout(1500); pg.click("#ckTabs [data-ckv=work]"); pg.wait_for_timeout(700)
            r = pg.evaluate(SEE)
            chk(f"{T} 화면 밖 줄은 그리지 않음", r["n"] >= 240 and r["skip"] >= r["n"] * .7, r)
            chk(f"{T} 제목 줄과 칸 자리가 같음 · 글자 안 잘림 · 옆으로 안 넘침", r["same"] and not r["cut"] and r["over"] <= 1, r)
            if w > 860:
                if SD: pg.evaluate("document.querySelector('#tableCard').scrollIntoView()"); pg.wait_for_timeout(200); pg.screenshot(path=os.path.join(SD, f"fast-{ed}-{w}.png"))
                pg.locator("#tableWrap [data-act=edit]").first.click(); pg.wait_for_timeout(400)
                e = pg.evaluate("()=>[...document.querySelectorAll('#tableWrap [data-edit]')].map(i=>{const a=i.getBoundingClientRect(),t=i.closest('td').getBoundingClientRect();return [i.dataset.edit,Math.round(a.width),a.right<=t.right+1]})")
                chk(f"{T} 표에서 고치기: 입력칸이 칸 안에 들어감", len(e) >= 3 and all(x[1] >= 34 and x[2] for x in e), e)
                if SD: pg.screenshot(path=os.path.join(SD, f"fast-edit-{ed}-{w}.png"))
                pg.locator("#tableWrap [data-act=cancel]").first.click(); pg.wait_for_timeout(300)
            last = pg.locator("#tableWrap [data-act=sel]").last; last.scroll_into_view_if_needed(); pg.wait_for_timeout(300); last.check(); pg.wait_for_timeout(400)
            chk(f"{T} 맨 아래 줄까지 내려가 체크", pg.locator("#tableWrap [data-act=sel]").last.is_checked())
            chk(f"{T} 화면 오류 없음", not errs, errs[:3]); ctx.close()
    b.close()
print(f"결과: 통과 {sum(ok)} · 실패 {len(ok)-sum(ok)}")
sys.exit(0 if all(ok) else 1)
