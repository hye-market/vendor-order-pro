// 카드 문자·알림 → 가계부 지출 (폰의 단축어·MacroDroid 가 연결 주소로 보내면 받아요)
//  · 주소 …/functions/v1/ledger-card?k=열쇠  (업체마다 다른 열쇠, 가계부 화면에서 만들고 끊어요 — 이 열쇠로는 지출 넣기만 돼요, 장부 읽기 안 됨)
//  · 문자 원문은 저장도 기록(log)도 하지 않아요. 금액·가맹점·날짜만 뽑아서 ledger_card_in 으로
//  · scripts/card_sms.py --edge 가 card_sms_parse.js 를 합쳐서 만들어요 (직접 고치지 말 것)
import { createClient } from "npm:@supabase/supabase-js@2";
const H = { "Content-Type": "text/plain; charset=utf-8", "Cache-Control": "no-store" };
const db = createClient(Deno.env.get("SUPABASE_URL")!, Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!, { auth: { persistSession: false } });
const say = (t: string, status = 200) => new Response(t, { status, headers: H });
__PARSER__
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
