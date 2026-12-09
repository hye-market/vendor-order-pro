// 댓글 서버 시험 (가짜 유튜브·틱톡·가짜 Supabase) — node test.mjs
import assert from "node:assert/strict";
process.env.IDLE_MS = "1500";
const M = await import("./server.mjs");
const sent = []; M.setBroadcast(async (s, msgs) => { for (const m of msgs) sent.push({ room: s.room, ref: s.ref, ...m }); });
M.setCheckUser(async (ref, key, token) => token === "good");
let emitT = null, stopped = 0;
M.SOURCES.tiktok = async (id, emit) => { if (id === "offline") { const e = new Error("User is offline"); e.name = "UserOfflineError"; throw e; } if (id === "notonline") throw new Error("The requested user isn't online :("); emitT = emit; return () => { stopped++; }; };
M.SOURCES.youtube = async (id, emit) => { M.ytId(id); setTimeout(() => emit({ u: "UC1", n: "@유튜브손님", t: "2번 주세요" }), 20); return () => { stopped++; }; };
await new Promise((r) => M.server.listen(0, r)); const base = `http://127.0.0.1:${M.server.address().port}`;
const post = (p, b) => fetch(base + p, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(b) }).then(async (r) => ({ code: r.status, j: await r.json() }));
const ok = { ref: "pderfthftwkemhyxwrzx", key: "sb_publishable_abc", token: "good", room: "room0123456789ab" };
let n = 0; const t = async (name, f) => { await f(); n++; console.log("✅", name); };
const wait = (ms) => new Promise((r) => setTimeout(r, ms));

await t("health", async () => { const r = await fetch(base + "/health").then((r) => r.json()); assert.equal(r.ok, true); });
await t("모르는 업체 서버 거절", async () => { const r = await post("/start", { ...ok, ref: "zzzzzzzzzzzzzzzzzzzz", src: "tiktok", id: "a" }); assert.equal(r.code, 403); });
await t("로그인 안 됨 거절", async () => { const r = await post("/start", { ...ok, token: "bad", src: "tiktok", id: "a" }); assert.equal(r.code, 401); });
await t("비밀 키(sb_secret) 거절", async () => { const r = await post("/start", { ...ok, key: "sb_secret_x", src: "tiktok", id: "a" }); assert.equal(r.code, 400); });
await t("틱톡 라이브 아님 안내", async () => { const r = await post("/start", { ...ok, src: "tiktok", id: "@offline" }); assert.equal(r.j.ok, false); assert.match(r.j.error, /라이브 중이 아니에요/); });
await t("틱톡 「isn't online」도 라이브 아님 안내", async () => { const r = await post("/start", { ...ok, src: "tiktok", id: "notonline" }); assert.equal(r.j.ok, false); assert.match(r.j.error, /라이브 중이 아니에요/); });
await t("틱톡 연결 + 댓글 전달", async () => {
  sent.length = 0; const r = await post("/start", { ...ok, src: "tiktok", id: "https://www.tiktok.com/@hyemarket/live" }); assert.equal(r.j.ok, true);
  emitT({ u: "momo_1", n: "모모", t: "니트 아이보리요" }); emitT({ u: "corn", n: "콘칩", t: "저도요" }); await wait(400);
  const cs = sent.filter((m) => m.ev === "c"); assert.equal(cs.length, 2); assert.equal(cs[0].p.n, "모모"); assert.equal(cs[0].p.t, "니트 아이보리요"); assert.equal(cs[0].room, ok.room);
  assert.ok(sent.some((m) => m.ev === "s" && m.p.state === "connected"));
});
await t("ping 상태", async () => { const r = await post("/ping", ok); assert.equal(r.j.on, true); assert.equal(r.j.n, 2); assert.equal(r.j.src, "tiktok"); });
await t("방송 끝나면 자동 종료 알림", async () => { sent.length = 0; emitT(null, "ended"); await wait(100); assert.ok(sent.some((m) => m.ev === "s" && m.p.state === "ended")); const r = await post("/ping", ok); assert.equal(r.j.on, false); });
await t("유튜브 주소 → 댓글(@ 빼고)", async () => { sent.length = 0; const r = await post("/start", { ...ok, src: "youtube", id: "https://www.youtube.com/watch?v=abcdefghijk" }); assert.equal(r.j.ok, true); await wait(400); const c = sent.find((m) => m.ev === "c"); assert.equal(c.p.n, "유튜브손님"); });
await t("틱톡·유튜브 동시 연결 (유튜브 켠 채로 틱톡 켜도 유튜브 안 끊김)", async () => { const s0 = stopped; const r = await post("/start", { ...ok, src: "tiktok", id: "newid" }); assert.equal(r.j.ok, true); assert.equal(stopped, s0); const p = (await post("/ping", ok)).j; assert.equal(p.srcs.tiktok.state, "connected"); assert.equal(p.srcs.youtube.state, "connected"); });
await t("두 곳 댓글이 한 방으로 + 어디서 왔는지(src) + 번호 안 겹침", async () => {
  sent.length = 0; emitT({ u: "tt1", n: "틱손님", t: "L 2개" }); await wait(400);
  const all = sent.filter((m) => m.ev === "c"); assert.ok(all.some((m) => m.p.src === "tiktok" && m.p.n === "틱손님"));
  const r = await post("/start", { ...ok, src: "youtube", id: "@hyemarket" }); assert.equal(r.j.ok, true); await wait(400);
  const cs = sent.filter((m) => m.ev === "c"); const yt = cs.find((m) => m.p.src === "youtube"), tt = cs.find((m) => m.p.src === "tiktok");
  assert.ok(yt && tt); assert.notEqual(yt.p.i, tt.p.i); assert.ok(cs.every((m) => m.room === ok.room));
});
await t("같은 곳 다시 연결하면 그곳만 새로 (다른 곳은 그대로)", async () => { const s0 = stopped; await post("/start", { ...ok, src: "tiktok", id: "other" }); assert.equal(stopped, s0 + 1); const p = (await post("/ping", ok)).j; assert.equal(p.srcs.tiktok.id, "other"); assert.equal(p.srcs.youtube.state, "connected"); });
await t("한 곳만 끊기 (유튜브만)", async () => { const r = await post("/stop", { ...ok, src: "youtube" }); assert.equal(r.j.ok, true); const p = (await post("/ping", ok)).j; assert.equal(p.on, true); assert.equal(p.srcs.youtube, undefined); assert.equal(p.srcs.tiktok.state, "connected"); });
await t("한 곳 방송 끝나도 다른 곳은 그대로", async () => { await post("/start", { ...ok, src: "youtube", id: "@hyemarket" }); sent.length = 0; emitT(null, "ended"); await wait(100); assert.ok(sent.some((m) => m.ev === "s" && m.p.state === "ended" && m.p.src === "tiktok")); const p = (await post("/ping", ok)).j; assert.equal(p.srcs.tiktok, undefined); assert.equal(p.srcs.youtube.state, "connected"); });
await t("다른 업체 방은 따로", async () => { const r = await post("/ping", { ...ok, room: "otherroom12345" }); assert.equal(r.j.on, false); });
await t("끊기 (전부)", async () => { await post("/start", { ...ok, src: "tiktok", id: "x2" }); const r = await post("/stop", ok); assert.equal(r.j.ok, true); const p = (await post("/ping", ok)).j; assert.equal(p.on, false); assert.deepEqual(p.srcs, {}); });
await t("유튜브 주소 해석", async () => {
  assert.deepEqual(M.ytId("https://youtu.be/abcdefghijk"), { liveId: "abcdefghijk" }); assert.deepEqual(M.ytId("https://www.youtube.com/live/abcdefghijk?si=x"), { liveId: "abcdefghijk" });
  assert.deepEqual(M.ytId("@hyemarket"), { handle: "@hyemarket" }); assert.deepEqual(M.ytId("https://www.youtube.com/@혜마켓라이브/live"), { handle: "@혜마켓라이브" });
  assert.deepEqual(M.ytId("UCabcdefghijklmnopqrstuv"), { channelId: "UCabcdefghijklmnopqrstuv" }); assert.equal(M.ttId("@hye.market_1"), "hye.market_1");
});
await t("앱 소식 없으면 자동 정리(10분 → 시험 1.5초)", async () => { await post("/start", { ...ok, src: "tiktok", id: "x" }); await wait(62000); assert.equal((await post("/ping", ok)).j.on, false); });
const TOTAL = 19; console.log(`\n통과 ${n}/${TOTAL}`); process.exit(n === TOTAL ? 0 : 1);
