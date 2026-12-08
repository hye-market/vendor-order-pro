// 오더혜 라방 댓글 서버
// 업체 앱이 「연결」을 누르면 → 유튜브·틱톡 라방 댓글을 받아서 → 그 업체 Supabase 실시간 방(cmt-<비밀 방 이름>)으로 보내요.
// 저장하는 것 없음(댓글은 흘려보내기만). 비밀 키 없음: 업체 앱의 공개 키(sb_publishable_)로 방송해요.
// 오더혜에 로그인한 사람만 쓸 수 있어요(접속 토큰을 그 업체 서버에 확인). 업체 서버 목록 = ../app/s/*.json + EXTRA_REFS.
import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const DIR = path.dirname(fileURLToPath(import.meta.url));
const PORT = Number(process.env.PORT || 8787);
const IDLE_MS = Number(process.env.IDLE_MS || 10 * 60 * 1000);     // 앱이 10분 동안 소식이 없으면 끊어요
const MAX_SESSIONS = Number(process.env.MAX_SESSIONS || 60);
const MAX_PER_ROOM_MIN = 600;                                       // 방 하나에 1분 최대 600개 (넘치면 버려요)

// ── 허용 업체 서버 ──
function loadRefs() {
  const refs = new Set((process.env.EXTRA_REFS || "").split(",").map((s) => s.trim()).filter(Boolean));
  for (const d of [path.join(DIR, "..", "app", "s"), path.join(DIR, "shops")]) {
    try { for (const f of fs.readdirSync(d)) if (f.endsWith(".json")) { const j = JSON.parse(fs.readFileSync(path.join(d, f), "utf8")); if (j.ref) refs.add(j.ref); } } catch {}
  }
  try { for (const r of JSON.parse(fs.readFileSync(path.join(DIR, "refs.json"), "utf8")).refs || []) refs.add(r); } catch {}
  refs.add("pderfthftwkemhyxwrzx"); // live-order (혜마켓·셀러헬퍼식 업체·체험상점)
  return refs;
}
let REFS = loadRefs();
setInterval(() => { REFS = loadRefs(); }, 10 * 60 * 1000).unref();

// ── 소스 (시험할 때는 가짜로 바꿔 끼워요) ──
export const SOURCES = {
  async tiktok(id, emit) {
    const { TikTokLiveConnection, WebcastEvent, ControlEvent } = await import("tiktok-live-connector");
    const c = new TikTokLiveConnection(id, process.env.EULER_API_KEY ? { signApiKey: process.env.EULER_API_KEY } : {});
    c.on(WebcastEvent.CHAT, (d) => emit({ u: d.user?.uniqueId || "", n: d.user?.nickname || d.user?.uniqueId || "", t: d.comment || "" }));
    c.on(WebcastEvent.STREAM_END, () => emit(null, "ended"));
    c.on(ControlEvent.DISCONNECTED, () => emit(null, "disconnected"));
    await c.connect();
    return () => c.disconnect().catch(() => {});
  },
  async youtube(id, emit) {
    const { LiveChat } = await import("youtube-chat");
    const lc = new LiveChat(ytId(id));
    lc.on("chat", (ci) => emit({ u: ci.author?.channelId || "", n: (ci.author?.name || "").replace(/^@/, ""), t: (ci.message || []).map((m) => m.text ?? m.emojiText ?? "").join("") }));
    lc.on("end", () => emit(null, "ended"));
    lc.on("error", (e) => console.warn("[yt]", String(e && e.message || e)));
    const ok = await lc.start(); if (!ok) throw new Error("유튜브 라이브를 찾지 못했어요");
    return () => lc.stop();
  },
};

// 유튜브 주소·핸들·채널 → youtube-chat 형식
export function ytId(s) {
  s = String(s || "").trim();
  let m = s.match(/(?:v=|youtu\.be\/|\/live\/|\/shorts\/)([\w-]{11})/); if (m) return { liveId: m[1] };
  m = s.match(/\/channel\/(UC[\w-]{22})/) || s.match(/^(UC[\w-]{22})$/); if (m) return { channelId: m[1] };
  m = s.match(/@([\w.\-가-힣]+)/) || s.match(/^([\w.\-가-힣]+)$/); if (m && !/^[\w-]{11}$/.test(m[1])) return { handle: "@" + m[1] };
  if (/^[\w-]{11}$/.test(s)) return { liveId: s };
  throw new Error("유튜브 주소를 알아보지 못했어요");
}
export function ttId(s) {
  s = String(s || "").trim(); const m = s.match(/tiktok\.com\/@([\w.]+)/) || s.match(/^@?([\w.]+)$/);
  if (!m) throw new Error("틱톡 아이디를 알아보지 못했어요"); return m[1];
}

// ── 업체 방으로 보내기 (Supabase 실시간 방송 REST) ──
async function broadcast(sess, msgs) {
  const r = await fetch(`https://${sess.ref}.supabase.co/realtime/v1/api/broadcast`, {
    method: "POST", headers: { apikey: sess.key, "content-type": "application/json" },
    body: JSON.stringify({ messages: msgs.map((m) => ({ topic: "cmt-" + sess.room, event: m.ev, payload: m.p, private: false })) }),
  });
  if (!r.ok && r.status !== 202) throw new Error("broadcast " + r.status);
}
export let BROADCAST = broadcast; export function setBroadcast(f) { BROADCAST = f; }

const sessions = new Map(); // room → { ref, key, room, src, id, stop, buf, timer, seen, at, n, minute, cnt, state }
function status(s, state, msg = "") { s.state = state; s.msg = msg; queue(s, { ev: "s", p: { state, msg, src: s.src, id: s.id, n: s.n } }, true); }
function queue(s, m, now) {
  s.buf.push(m); if (now) return flush(s);
  if (!s.timer) s.timer = setTimeout(() => flush(s), 250);
}
async function flush(s) {
  clearTimeout(s.timer); s.timer = null; if (!s.buf.length) return; const b = s.buf.splice(0, 100);
  try { await BROADCAST(s, b); } catch (e) { console.warn("[보내기 실패]", s.room.slice(0, 6), String(e.message || e)); }
  if (s.buf.length) s.timer = setTimeout(() => flush(s), 50);
}
async function stop(room, why = "stopped") {
  const s = sessions.get(room); if (!s) return; sessions.delete(room);
  try { await s.stop?.(); } catch {}
  status(s, why === "ended" ? "ended" : "stopped"); await flush(s);
}
async function start({ ref, key, room, src, id }) {
  if (sessions.has(room)) await stop(room, "restart");
  if (sessions.size >= MAX_SESSIONS) throw new Error("서버가 바빠요. 잠시 뒤 다시 눌러 주세요");
  const s = { ref, key, room, src, id, buf: [], timer: null, at: Date.now(), n: 0, minute: 0, cnt: 0, seen: new Set() };
  sessions.set(room, s); status(s, "connecting");
  const emit = (c, ev) => {
    if (sessions.get(room) !== s) return;
    if (!c) { if (ev === "ended") stop(room, "ended"); else if (ev === "disconnected") status(s, "reconnecting", "연결이 끊겨서 다시 붙는 중"); return; }
    const mi = Math.floor(Date.now() / 60000); if (mi !== s.minute) { s.minute = mi; s.cnt = 0; } if (++s.cnt > MAX_PER_ROOM_MIN) return;
    const t = String(c.t || "").slice(0, 200), n = String(c.n || c.u || "").replace(/^@/, "").trim().slice(0, 40); if (!n) return;
    s.n++; queue(s, { ev: "c", p: { i: s.n, src, u: String(c.u || "").slice(0, 60), n, t, ts: Date.now() } });
  };
  try { const id2 = src === "tiktok" ? ttId(id) : id; s.stop = await SOURCES[src](id2, emit); }
  catch (e) { sessions.delete(room); const msg = errText(e, src); status(s, "error", msg); await flush(s); throw new Error(msg); }
  if (sessions.get(room) === s) status(s, "connected");
}
function errText(e, src) {
  const m = String(e && (e.message || e)) || "";
  if (/offline|not live|UserOffline|isn't live|LIVE has ended/i.test(m) || (e && e.name === "UserOfflineError")) return src === "tiktok" ? "지금 이 틱톡 아이디로 라이브 중이 아니에요" : "지금 라이브 중이 아니에요";
  if (/알아보지|찾지/.test(m)) return m;
  if (/rate|429|limit/i.test(m)) return "잠깐 너무 많이 눌렀어요. 1분 뒤 다시 눌러 주세요";
  return (src === "tiktok" ? "틱톡" : "유튜브") + " 연결 실패: " + m.slice(0, 120);
}
setInterval(() => { const now = Date.now(); for (const [room, s] of sessions) if (now - s.at > IDLE_MS) stop(room, "idle"); }, 60000).unref();

// ── 로그인 확인 ──
const authCache = new Map();
export let CHECK_USER = async (ref, key, token) => {
  const k = ref + token; const c = authCache.get(k); if (c && c > Date.now()) return true;
  const r = await fetch(`https://${ref}.supabase.co/auth/v1/user`, { headers: { apikey: key, authorization: "Bearer " + token } });
  if (!r.ok) return false; authCache.set(k, Date.now() + 5 * 60 * 1000); if (authCache.size > 5000) authCache.clear(); return true;
};
export function setCheckUser(f) { CHECK_USER = f; }

function send(res, code, obj) { res.writeHead(code, { "content-type": "application/json; charset=utf-8", "access-control-allow-origin": "*", "access-control-allow-headers": "content-type", "access-control-allow-methods": "GET,POST,OPTIONS", "cache-control": "no-store" }); res.end(JSON.stringify(obj)); }
async function body(req) { let s = ""; for await (const ch of req) { s += ch; if (s.length > 20000) throw new Error("too big"); } return s ? JSON.parse(s) : {}; }

export const server = http.createServer(async (req, res) => {
  const u = new URL(req.url, "http://x");
  if (req.method === "OPTIONS") return send(res, 204, {});
  if (u.pathname === "/" || u.pathname === "/health") return send(res, 200, { ok: true, name: "오더혜 댓글 서버", sessions: sessions.size });
  if (req.method !== "POST") return send(res, 404, { error: "없는 주소" });
  let b; try { b = await body(req); } catch { return send(res, 400, { error: "잘못된 요청" }); }
  const { ref, key, token, room } = b;
  if (!/^[a-z0-9]{20}$/.test(ref || "") || !REFS.has(ref)) return send(res, 403, { error: "등록된 오더혜 업체가 아니에요" });
  if (!/^sb_publishable_[\w-]+$/.test(key || "") || !token || !/^[a-z0-9]{12,64}$/.test(room || "")) return send(res, 400, { error: "잘못된 요청" });
  try { if (!(await CHECK_USER(ref, key, token))) return send(res, 401, { error: "다시 로그인해 주세요" }); }
  catch { return send(res, 502, { error: "로그인 확인 실패 — 잠시 뒤 다시" }); }
  const s = sessions.get(room);
  if (u.pathname === "/ping") { if (s) s.at = Date.now(); return send(res, 200, { ok: true, on: !!s, state: s ? s.state : "off", n: s ? s.n : 0, src: s?.src, id: s?.id }); }
  if (u.pathname === "/stop") { await stop(room); return send(res, 200, { ok: true }); }
  if (u.pathname === "/start") {
    const src = b.src === "youtube" ? "youtube" : b.src === "tiktok" ? "tiktok" : ""; const id = String(b.id || "").trim().slice(0, 200);
    if (!src || !id) return send(res, 400, { error: "틱톡 아이디나 유튜브 주소를 넣어 주세요" });
    try { await start({ ref, key, room, src, id }); return send(res, 200, { ok: true, state: "connected" }); }
    catch (e) { return send(res, 200, { ok: false, error: String(e.message || e) }); }
  }
  send(res, 404, { error: "없는 주소" });
});

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  server.listen(PORT, () => console.log(`오더혜 댓글 서버 :${PORT} · 업체 서버 ${REFS.size}곳`));
  const bye = async () => { for (const r of [...sessions.keys()]) await stop(r, "stopped"); process.exit(0); };
  process.on("SIGTERM", bye); process.on("SIGINT", bye);
}
