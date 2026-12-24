// @ts-nocheck
// 카드 문자·알림 → 가계부 지출 (폰의 단축어·MacroDroid 가 연결 주소로 보내면 받아요)
//  · 주소 …/functions/v1/ledger-card?k=열쇠  (업체마다 다른 열쇠, 가계부 화면에서 만들고 끊어요 — 이 열쇠로는 지출 넣기만 돼요, 장부 읽기 안 됨)
//  · 문자 원문은 저장도 기록(log)도 하지 않아요. 금액·가맹점·날짜만 뽑아서 ledger_card_in 으로
//  · scripts/card_sms.py --edge 가 card_sms_parse.js 를 합쳐서 만들어요 (직접 고치지 말 것)
import { createClient } from "npm:@supabase/supabase-js@2";
const H = { "Content-Type": "text/plain; charset=utf-8", "Cache-Control": "no-store" };
const db = createClient(Deno.env.get("SUPABASE_URL")!, Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!, { auth: { persistSession: false } });
const say = (t: string, status = 200) => new Response(t, { status, headers: H });
/* 카드 문자·알림 한 건 읽기 — 가계부 화면(붙여넣기)과 서버(edge function ledger-card)가 같은 코드를 써요 (scripts/card_sms.py 가 넣음)
   cardSmsParse(글, 지금) → { ok:true, d, hm, amount, vendor, card, cancel, cat }  또는  { ok:false, why } */
var CARD_CATS = [
  ['택배·배송비', /대한통운|CJ ?로지스|한진택배|롯데택배|로젠|우체국|우편|택배|퀵서비스|배송/i],
  ['포장재', /포장|박스|봉투|패키지/],
  ['광고·마케팅', /메타|META|FACEBK|페이스북|인스타|구글 ?애즈|GOOGLE ?ADS|광고|틱톡|TIKTOK/i],
  ['통신비', /SK ?텔레콤|SKT|KT(?![A-Z&])|LG ?U|유플러스|통신|알뜰폰/i],
  ['차량·유류비', /주유|에너지|칼텍스|S-?OIL|오일|현대오일|충전소|주차|하이패스|도로공사|톨게이트|카센터|정비|세차/i],
  ['상품매입', /도매|사입|신상마켓|동대문|남대문|의류|어패럴|1688|알리바바|ALIBABA|타오바오/i],
  ['소모품', /다이소|문구|오피스디포|알파문고|쿠팡|이마트|홈플러스|코스트코/],
  ['세금과공과', /국세|지방세|세무서|구청|시청|위택스|홈택스/],
  ['4대보험', /건강보험|국민연금|고용보험|산재보험/],
  ['임차료', /임대|월세|관리비/],
  ['복리후생비', /식당|김밥|커피|스타벅스|카페|투썸|이디야|메가엠지씨|컴포즈|배달의민족|우아한형제|요기요|버거|맥도날드|치킨|피자|분식|편의점|GS25|CU(?![A-Z])|씨유|세븐일레븐|이마트24/i]
];
function cardCat(v) { for (var i = 0; i < CARD_CATS.length; i++) if (CARD_CATS[i][1].test(v || '')) return CARD_CATS[i][0]; return '기타'; }
function cardSmsParse(text, now) {
  var no = function (why) { return { ok: false, why: why }; }, p2 = function (n) { n = +n; return (n < 10 ? '0' : '') + n; };
  var s = String(text || '').replace(/[\u200b\ufeff]/g, '').replace(/[\u00a0\u3000]/g, ' ').replace(/\r/g, '').replace(/，/g, ',').replace(/（/g, '(').replace(/）/g, ')');
  if (!s.trim()) return no('빈 글');
  if (/인증 ?번호|본인 ?확인/.test(s)) return no('인증번호 문자');
  if (/거절|승인 ?불가|한도 ?초과|잔액 ?부족|결제 ?실패|승인 ?실패/.test(s)) return no('승인되지 않은 결제');
  if (/청구|명세서|결제 ?예정|결제 ?대금|납부 ?(안내|예정|기한)|자동 ?납부 ?신청/.test(s)) return no('청구·결제 예정 안내');
  if (/정산|새 ?주문|주문 ?접수|판매 ?대금|블로그페이|BLOGPAY/i.test(s)) return no('판매·정산 알림 (지출 아님)');
  if (/^\s*\(?광고\)?/.test(s.replace(/\[[^\]]*\]/g, ''))) return no('광고');
  if (/입금/.test(s) && !/승인/.test(s)) return no('입금 알림');
  if (!/승인|결제|일시불|할부|체크카드|카드 ?사용|이용 ?금액|사용 ?금액|취소/.test(s)) return no('카드 결제 문자가 아니에요');
  var cancel = /취소|환불/.test(s);
  /* 카드 이름 */
  var card = '', cm = s.match(/(KB국민|국민|신한|삼성|현대|롯데|하나|우리|NH농협|농협|NH|BC|비씨|씨티|카카오뱅크|카카오페이|토스뱅크|토스|케이뱅크|네이버페이|IBK기업|기업|새마을금고|MG|신협|우체국|수협|광주|전북|제주|SC제일)\s?(?:은행)?\s?(체크)?(?:카드)?/);
  if (cm) card = cm[1].replace(/^KB국민$/, '국민').replace(/^(NH농협|NH)$/, '농협').replace(/^BC$/, '비씨').replace(/^IBK기업$/, '기업') + (/체크/.test(s) ? '체크' : /페이|뱅크|토스/.test(cm[1]) ? '' : '카드');
  /* 누적·잔액·한도 같은 숫자는 먼저 지워요 (결제 금액으로 착각하지 않게) */
  var t = s.replace(/(총 ?누적|누적|잔액|잔여 ?한도|이용 ?가능|한도|포인트|적립|캐시백|할인|이번 ?달|월 ?누계|누계)[^\n\d]{0,12}[\d,]+ ?(원|P|점)?/gi, '\n');
  if (/(USD|US\$|JPY|CNY|EUR|GBP|HKD|VND|THB|[$¥€£]) ?[\d,]+(\.\d+)?|[\d,]+\.\d{2} ?(USD|CNY|EUR|GBP|HKD)/i.test(t) && !/[\d,]+ ?원/.test(t)) return no('해외 결제 (원화 금액이 없어요)');
  /* 날짜·시각 */
  now = now || new Date();
  var k = new Date(now.getTime() + 9 * 3600e3), Y = k.getUTCFullYear(), M = k.getUTCMonth() + 1, D = k.getUTCDate(), hm = '', at = -1, m;
  var y0 = 0, mo = 0, da = 0;
  if ((m = t.match(/(20\d\d)[-./년] ?(\d{1,2})[-./월] ?(\d{1,2})일?/))) { y0 = +m[1]; mo = +m[2]; da = +m[3]; }
  else if ((m = t.match(/(?:^|[^\d,.])(\d{1,2})[\/월.\-] ?(\d{1,2})일?(?=[ \n(]|\d\d:|$)/)) && +m[1] >= 1 && +m[1] <= 12 && +m[2] >= 1 && +m[2] <= 31) { mo = +m[1]; da = +m[2]; }
  else m = null;
  if (m) { t = t.replace(m[0], '\u0001'); }
  var h = t.match(/(오전|오후)? ?(\d{1,2}):(\d{2})(:\d{2})?/);
  if (h && +h[2] < 24 && +h[3] < 60) { var hh = +h[2]; if (h[1] === '오후' && hh < 12) hh += 12; if (h[1] === '오전' && hh === 12) hh = 0; hm = p2(hh) + ':' + h[3]; t = t.replace(h[0], '\u0001'); }
  if (mo) {
    if (!y0) { y0 = Y; if (Date.UTC(y0, mo - 1, da) > Date.UTC(Y, M - 1, D) + 864e5 * 2) y0--; }
  } else { y0 = Y; mo = M; da = D; }
  var chk = new Date(Date.UTC(y0, mo - 1, da)); if (chk.getUTCMonth() !== mo - 1) return no('날짜를 못 읽었어요');
  /* 금액: 「○원」 먼저, 없으면 쉼표 있는 숫자 */
  var a = t.match(/([\d,]*\d) ?원/) || t.match(/(?:^|[\s\u0001)])(\d{1,3}(?:,\d{3})+)(?=[\s\n(]|$)/);
  if (!a) return no('금액을 못 찾았어요');
  var amount = parseInt(a[1].replace(/,/g, ''), 10);
  if (!amount || amount > 1e9) return no('금액을 못 찾았어요');
  t = t.replace(a[0], '\n');
  /* 가맹점: 나머지 낱말을 다 지우고 남은 것. 날짜·시각 뒤에 있는 것을 먼저 골라요 */
  t = t.replace(/\[[^\]\n]*\]/g, '\n')
    .replace(/[가-힣]\*+[가-힣]{0,2} ?님?|[가-힣]{2,4} ?(고객)?님(?=[\s,(]|$)/g, '\n')
    .replace(/(KB국민|국민|신한|삼성|현대|롯데|하나|우리|NH농협|농협|NH|BC|비씨|씨티|카카오뱅크|카카오페이|토스뱅크|토스|케이뱅크|네이버페이|IBK기업|기업|SC제일)\s?(은행)? ?(?:[A-Z]{1,4}\d? ?)?(신용|체크)?(카드)?(?=[\s\d(*\[]|승인|취소|결제|체크|사용|$)( ?\(?[\d*]{2,}\)?)?/g, '\n')
    .replace(/(신용|체크|법인|개인|기업)? ?카드 ?(출금|결제|승인|사용)?(?=[\s\d(*]|$)/g, '\n')
    .replace(/(해외|국내|온라인|자동)? ?(부분 ?)?(승인|결제|사용|이용|매입|취소|환불) ?(이|가)? ?(금액|내역|안내|알림|완료|취소|접수|처리)?(되었|됐|했)?(습니다|어요|음)?(?=[\s\u0001().,:!|\d]|$)/g, '\n')
    .replace(/일시불|할부 ?\d* ?개월|\d+ ?개월( ?할부)?|할부|체크(?=[\s\n]|$)|금액|가맹점(명)?|사용처|거래처|일시(?=[\s:]|$)|승인 ?번호 ?:? ?\d+/g, '\n')
    .replace(/https?:\S+|\d{2,4}-\d{3,4}-\d{4}/g, '\n')
    .replace(/\(?[\d]*\*+[\d*]*\)?|\(\d{3,4}\)/g, '\n')
    .replace(/\(\s*\)/g, '\n');
  var clean = function (x) { return x.replace(/[|:]/g, '\n').split('\n').map(function (v) { return v.replace(/^[\s,.\-·/()]+|[\s,.\-·/(]+$/g, '').replace(/^\d{3,4}$/, '').replace(/ {2,}/g, ' ').trim(); }).filter(function (v) { return v.length > 1 && !/^[\d,.\s]+$/.test(v) && !/^(에서|으로|입니다|님)$/.test(v); }); };
  var parts = t.split('\u0001'), after = parts.length > 1 ? clean(parts[parts.length - 1]) : [], all = clean(parts.join('\n'));
  var vendor = (after[0] || all[0] || '').replace(/ ?에서$/, '').slice(0, 40);
  return { ok: true, d: y0 + '-' + p2(mo) + '-' + p2(da), hm: hm, amount: amount, vendor: vendor, card: card, cancel: cancel, cat: cardCat(vendor) };
}
/* 여러 건을 한꺼번에 붙여 넣었을 때 나누기 */
function cardSmsSplit(text) {
  var s = String(text || '').replace(/\r/g, '');
  var a = /\[(Web|국제)발신\]/i.test(s) ? s.split(/(?=\[(?:Web|국제)발신\])/i) : s.split(/\n\s*\n/);
  if (a.length === 1) { var ls = s.split('\n').filter(function (x) { return x.trim(); }); if (ls.length > 1 && ls.every(function (x) { return /\d ?원/.test(x) && /승인|결제|취소/.test(x); })) a = ls; }
  return a.filter(function (x) { return x.trim(); });
}
function words(x: unknown): string { return typeof x === "string" ? x : x && typeof x === "object" ? Object.values(x).map(words).filter(Boolean).join("\n") : ""; }
Deno.serve(async (req) => {
  if (req.method !== "POST") return say("POST 로 보내 주세요", 405);
  const k = new URL(req.url).searchParams.get("k") || "";
  if (!/^lc[0-9a-f]{40}$/.test(k)) return say("연결 주소가 맞지 않아요", 401);
  if (Number(req.headers.get("content-length") || 0) > 20000) return say("글이 너무 길어요", 413);
  let text = "";
  try {
    const type = req.headers.get("content-type") || "";
    if (type.includes("multipart/form-data")) text = [...(await req.formData()).values()].filter((v) => typeof v === "string").join("\n");
    else {
      const raw = (await req.text()).slice(0, 20000);
      text = raw;
      if (type.includes("x-www-form-urlencoded") && /^[\w.~%+-]+=/.test(raw)) text = [...new URLSearchParams(raw).values()].join("\n");
      else if (/^\s*[{\[]/.test(raw)) { try { text = words(JSON.parse(raw)) || raw; } catch { /* 문자 안의 [Web발신] 등 → 그대로 */ } }
    }
  } catch { return say("글을 못 읽었어요", 400); }
  text = text.slice(0, 2000);
  const test = /연결 ?시험/.test(text);
  const p = test ? { ok: false, why: "연결 시험 성공" } : cardSmsParse(text, new Date());
  const { data, error } = await db.rpc("ledger_card_in", { p_key: k, p_row: p.ok ? p : null, p_text: text, p_note: p.ok ? "" : test ? p.why : "넣지 않음 · " + p.why });
  if (error) return say("잠시 뒤 다시 보내 주세요", 500);
  if (!data) return say("끊긴 연결 주소예요. 가계부에서 새 주소를 복사해 주세요", 401);
  return say("오더혜 가계부 · " + data.note);
});
