// 오더혜 업체용 홈 화면 위젯(갤럭시 앱) 숫자 창구 — 위젯 연결 열쇠(k)로 그 업체 현황판 건수·오늘 매출만 돌려줘요.
// 이름·전화·주소 없음, 읽기 전용. 열쇠는 업체가 앱에서 받고(hub_widget_key), 서버엔 sha256 만 있어요 (sql/hub-setup.sql).
import { createClient } from "npm:@supabase/supabase-js@2";
const H = { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "private, max-age=60" };
const db = createClient(Deno.env.get("SUPABASE_URL")!, Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!, { auth: { persistSession: false } });
const say = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status, headers: H });
Deno.serve(async (req) => {
  if (req.method !== "GET") return say({ error: "GET only" }, 405);
  const k = new URL(req.url).searchParams.get("k") || req.headers.get("x-widget-key") || "";
  if (!/^ow[0-9a-f]{64}$/.test(k)) return say({ error: "no_key" }, 401);
  const { data, error } = await db.rpc("widget_by_key", { p_key: k });
  if (error) return say({ error: "unavailable" }, 500);
  if (!data) return say({ error: "bad_key" }, 401);
  return say({ ...data, at: Date.now() });
});
