#!/usr/bin/env python3
"""⏱ 버벅임 재기 (가짜 서버 · 주문 2,010건 · 오늘 250건 · 기본 4배 느린 기기) — 숫자는 누른 뒤 화면이 바뀔 때까지 걸린 시간
사용: python3 scripts/speed_bench.py <npm 자료 폴더> <화면 폴더> [화면 너비 1366] [느리게 4] [prof]
  ONLY="이름 입력,단가+저장" 고른 것만 · TRACE=1 배치·칠하기 시간까지 · prof 어느 함수가 오래 걸렸는지
  고치기 전·후를 같은 컴퓨터에서 한 번씩 재서 견줘요 (숫자 자체는 기기마다 달라요)
"""
import sys, os, tempfile, json, time, datetime, random, re
R=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),"..")); S=tempfile.gettempdir()
if len(sys.argv)<3: sys.exit(__doc__)
A=sys.argv[1]; APP=sys.argv[2]; W=int(sys.argv[3]) if len(sys.argv)>3 else 1366; TH=float(sys.argv[4]) if len(sys.argv)>4 else 4; PROF=len(sys.argv)>5
sys.path.insert(0,R+"/scripts")
src=open(R+"/scripts/smoke_test.py").read().split("results = []")[0].replace("os.path.abspath(__file__)","'"+R+"/scripts/x'")
h=open(APP+"/index.html").read()
sys.argv=["x",APP,A]; 
_o='        if single: return fulfill_json(route, res[0]'
assert src.count(_o)==1
src=src.replace(_o,"""        N=len(res)
        for od in reversed((qs.get('order') or [''])[0].split(',')):
            f=od.split('.')
            if f[0]: res.sort(key=lambda r:(r.get(f[0]) is not None, r.get(f[0]) if r.get(f[0]) is not None else 0), reverse='desc' in f)
        of=int((qs.get('offset') or ['0'])[0]); lm=int((qs.get('limit') or ['1000'])[0]); res=res[of:of+min(lm,1000)]
"""+_o,1)
g={"__name__":"lib","__file__":R+"/scripts/x"}; exec(src,g)
old='        return fulfill_json(route, res, headers={"content-range": f"0-{max(len(res)-1,0)}/{len(res)}"})'
refs=re.findall(r"https://([a-z0-9]{20})\.supabase\.co",h)
class Any(str):
    def __eq__(s,o): return True
    __hash__=str.__hash__
g["PW_OK"]=Any("x")
DB=g["DB"]; random.seed(1); t0=datetime.date.today()
P=[f"상품{i}" if i%3 else str(i) for i in range(140)]; C=[f"고객이름{i}" for i in range(260)]
n=0
def add(d,k):
    global n
    for j in range(k):
        n+=1; i=n
        DB["orders"].append({"id":f"00000000-0000-0000-0000-{i:012d}","shop_id":"ztest","date":d.strftime("%y-%m-%d"),"customer_name":random.choice(C),"product_number":random.choice(P),"size":random.choice(["","FREE","블랙 L"]),"quantity":1,"unit_price":random.randrange(5,60)*1000,"is_paid":random.random()<.6,"is_card":False,"created_at":int(time.time()*1000)-i*60000,"channel":random.choice(["","라방","인스타"]),"ship":0,"updated_at":0})
add(t0,250)
for k in range(1,45): add(t0-datetime.timedelta(days=k),40)
for c in C: DB["customers"].append({"name":c,"shop_id":"ztest","phone":"010-1234-5678","address":"서울","memo":""})
print("orders",len(DB["orders"]))
r0=g["router"]
def router(route):
    u=route.request.url
    if "/npm/@supabase/supabase-js@2" in u: return g["static"](route,f"{A}/supabase-supabase-js-2.119.2/package/dist/umd/supabase.js")
    if "orioncactus/pretendard" in u or "pretendard@1.3.9" in u: return g["static"](route,f"{A}/pretendard/package/dist/web/variable/"+u.split("/dist/web/variable/")[1].replace(".min.css",".css"))
    m=re.match(r"https://([a-z0-9]{20})\.supabase\.co",u)
    if m: return g["supa"](route,route.request)
    return r0(route)
from playwright.sync_api import sync_playwright
INIT="""window.__ev=[];window.__lt=[];new PerformanceObserver(l=>l.getEntries().forEach(e=>{if(e.interactionId||/key|click|input|pointer/.test(e.name))__ev.push([e.name,Math.round(e.duration),Math.round(e.processingEnd-e.processingStart)])})).observe({type:'event',durationThreshold:16,buffered:true});new PerformanceObserver(l=>l.getEntries().forEach(e=>__lt.push([Math.round(e.startTime),Math.round(e.duration)]))).observe({type:'longtask',buffered:true});"""
with sync_playwright() as p:
    b=p.chromium.launch(); ctx=b.new_context(viewport={"width":W,"height":900 if W>800 else 844},service_workers="block",has_touch=W<800); ctx.add_init_script(INIT)
    if os.environ.get("CSS"): ctx.add_init_script("addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');s.textContent="+json.dumps(os.environ["CSS"])+";document.head.appendChild(s)})")
    pg=ctx.new_page(); errs=[]; pg.on("pageerror",lambda e:errs.append(str(e)[:200])); ctx.route("**/*",router)
    pg.set_default_timeout(3000)
    pg.goto(g["ORIGIN"]); pg.wait_for_selector("#lgForm",state="visible"); pg.wait_for_timeout(500)
    c=ctx.new_cdp_session(pg); c.send("Emulation.setCPUThrottlingRate",{"rate":TH})
    if PROF: c.send("Profiler.enable"); c.send("Profiler.setSamplingInterval",{"interval":500})
    TR=os.environ.get("TRACE"); ONLY=[x for x in os.environ.get("ONLY","").split(",") if x]
    def step(name,fn,wait=900):
        if ONLY and name!="로그인" and name not in ONLY: return
        if TR: b.start_tracing(page=pg,path=S+"/tr.json",categories=["devtools.timeline","disabled-by-default-devtools.timeline"])
        _step(name,fn,wait)
        if TR:
            b.stop_tracing(); ev=json.load(open(S+"/tr.json"))["traceEvents"]; a={}
            for e in ev:
                if e.get("ph")=="X" and e["name"] in ("UpdateLayoutTree","Layout","PrePaint","Paint","Layerize","Commit","HitTest","FunctionCall","ParseHTML","IntersectionObserverController::computeIntersections","MinorGC","MajorGC","EventDispatch","FireAnimationFrame","TimerFire"):
                    x=a.setdefault(e["name"],[0,0,0]); x[0]+=1; x[1]+=e["dur"]/1000; x[2]=max(x[2],e["dur"]/1000)
            print("     ",{k:(v[0],round(v[1]),round(v[2])) for k,v in sorted(a.items(),key=lambda z:-z[1][1])})
            big=sorted([e for e in ev if e.get("ph")=="X" and e["name"] in("Layout","UpdateLayoutTree")],key=lambda e:-e["dur"])[:5]
            for e in big: print("        ",e["name"],round(e["dur"]/1000),json.dumps(e["args"],ensure_ascii=False)[:260])
    def _step(name,fn,wait=900):
        pg.evaluate("()=>{__ev=[];__lt=[]}")
        if PROF: c.send("Profiler.start")
        try: fn()
        except Exception as e: print(f"{name:14s} -- skip {str(e).splitlines()[0][:90]}"); 
        pg.wait_for_timeout(wait)
        if PROF:
            pr=c.send("Profiler.stop")["profile"]; nodes={x["id"]:x for x in pr["nodes"]}; selft={}; dt=pr["timeDeltas"]
            par={}
            for x in pr["nodes"]:
                for k in x.get("children",[]): par[k]=x["id"]
            tot={}
            for s,d in zip(pr["samples"],dt):
                seen=set(); x=s; first=True
                while x:
                    f=nodes[x]["callFrame"]; k=f["functionName"]+":"+str(f["lineNumber"]+1)
                    if first: selft[k]=selft.get(k,0)+d; first=False
                    if k not in seen: tot[k]=tot.get(k,0)+d; seen.add(k)
                    x=par.get(x)
            skip=("(root)","(idle)")
            print("    self:",[(k,round(v/1000)) for k,v in sorted(selft.items(),key=lambda a:-a[1]) if not k.startswith(skip) and v>4000][:9]); print("    total:",[(k,round(v/1000)) for k,v in sorted(tot.items(),key=lambda a:-a[1]) if not k.startswith(("(",)) and v>6000][:16])
        ev,lt=pg.evaluate("()=>[__ev,__lt]")
        k=max([e[1] for e in ev],default=0); avg=[e[1] for e in ev if e[0]=="keydown" or e[0]=="click"]
        print(f"{name:14s} 반응 최대 {k:5d}ms  평균 {sum(avg)//max(1,len(avg)):4d}  | 멈칫 {len(lt)}번 최대 {max([l[1] for l in lt],default=0)} 합 {sum(l[1] for l in lt)}ms",flush=True)
    def login():
        pg.fill("#lgId","boss"); pg.fill("#lgPw","1234"); pg.click("#lgBtn"); pg.wait_for_selector("#app:not(.hide)",timeout=15000); pg.wait_for_timeout(5000)
    step("로그인",login)
    if pg.is_visible("#lgForm"): print(pg.inner_text("#lgForm"),errs,g["LOG"]["rest"][-5:],g["LOG"]["auth"],g["LOG"]["external"][-5:]); pg.screenshot(path=S+"/fail.png"); sys.exit(1)
    step("10초 가만히",lambda:pg.wait_for_timeout(9000))
    def click(sel,**k): pg.locator(sel).first.click(**k)
    step("탭 주문작업",lambda:click("#ckTabs [data-ckv=work]"))
    step("탭 현황판",lambda:click("#ckTabs [data-ckv=home]"))
    step("탭 주문작업2",lambda:click("#ckTabs [data-ckv=work]"))
    step("이름 입력",lambda:(click("#fName"),pg.keyboard.type("rhrorgka12",delay=180)))
    step("상품 입력",lambda:(click("#fProd"),pg.keyboard.type("tkdvna12",delay=180)))
    step("단가+저장",lambda:(click("#fPrice"),pg.keyboard.type("12000",delay=150),pg.keyboard.press("Enter")),2500)
    step("연속 저장",lambda:[(pg.fill("#fName",f"새손님{i}"),pg.fill("#fProd","77"),pg.fill("#fPrice","9000"),pg.press("#fPrice","Enter"),pg.wait_for_timeout(500)) for i in range(3)],2500)
    step("입금 체크",lambda:pg.locator("#tableCard [data-act=paid], #tableCard [data-act=pay], #tableCard [data-act=togglePaid]").first.dispatch_event("click"))
    step("검색",lambda:(click("#search"),pg.keyboard.type("고객이름12",delay=180)))
    step("검색 지움",lambda:pg.fill("#search",""))
    step("줄 선택",lambda:pg.locator("#tableCard [data-act=sel]").first.click())
    step("선택 해제",lambda:pg.locator("#tableCard [data-act=sel]").first.click())
    def scr():
        pg.mouse.move(W/2,500)
        for i in range(25): pg.mouse.wheel(0,400); pg.wait_for_timeout(40)
    step("스크롤",scr)
    pg.evaluate("scrollTo(0,0)")
    step("전체 날짜",lambda:pg.locator("#bAllDates").dispatch_event("click"),2500)
    step("전체날짜 스크롤",scr); pg.evaluate("scrollTo(0,0)")
    step("하루로 돌아가기",lambda:pg.locator("#bAllDates").dispatch_event("click"),1500)
    for nm,s_ in [x for x in (("고객 창","#bCrm"),("택배","#bParcel"),("설정","#bSettings"),("사용법","#bHelp"),("손익","#bPl")) if pg.locator(x[1]).count()]:
        step(nm,lambda:click(s_),1500); pg.keyboard.press("Escape"); pg.wait_for_timeout(300)
        pg.evaluate("()=>{const x=document.querySelector('#plRoot:not(.hide) [data-pl=close]')||document.querySelector('#pcRoot [data-pact=close]');x&&x.click()}")
        if nm=="고객 창" and pg.evaluate("()=>!!document.querySelector('#crmRoot:not(.hide)')"): pg.evaluate("()=>{const x=document.querySelector('#crmRoot [data-c=close],#crmRoot [data-act=close]');x&&x.click()}")
    print("DOM",pg.evaluate("document.querySelectorAll('*').length"),"errs",errs[:3])
    b.close()
