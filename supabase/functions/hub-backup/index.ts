// 오더혜 매일 자동 백업: 주문·고객·설정·가계부·라이브 데이터 → 비공개 저장소 hub-backups/YYYY-MM-DD.json.gz (14일 보관)
// 매일 새벽 3시 17분(한국) pg_cron 'hub-backup-daily' → public.ai_fn_call('hub-backup')
// 배포된 것과 같은 원본 (live-order 서버). 바꾸면 Supabase에 다시 배포해요.
import { createClient } from "jsr:@supabase/supabase-js@2";

const TABLES: Record<string, string | null> = {
  shops: "id", members: "user_id", shop_config: "shop_id", orders: "id", trash: "id", customers: null, customer_totals: null,
  memos: null, product_costs: null, sales_archive: null, parcel_customers: "id", ledger: "id", ledger_fixed: "id",
  ledger_docs: null, ledger_archive: null, ledger_card_keys: "shop_id", ledger_card_log: "id", live_settings: "shop_id", live_rooms: "id", live_products: "id",
  live_customers: "id", live_orders: "id", live_order_items: "id", hub_widget_keys: "shop_id",
};
const KEEP = 14;

Deno.serve(async () => {
  try {
    const sb = createClient(Deno.env.get("SUPABASE_URL")!, Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!, { auth: { persistSession: false } });
    const day = new Date(Date.now() + 9 * 3600e3).toISOString().slice(0, 10);
    const tables: Record<string, unknown[]> = {};
    for (const [t, ord] of Object.entries(TABLES)) {
      let rows: unknown[] = [];
      for (let from = 0; ; from += 1000) {
        let q = sb.from(t).select("*").range(from, from + 999);
        if (ord) q = q.order(ord, { ascending: true });
        const { data, error } = await q;
        if (error) throw new Error(`${t}: ${error.message}`);
        rows = rows.concat(data ?? []);
        if (!data || data.length < 1000) break;
      }
      tables[t] = rows;
    }
    const body = new TextEncoder().encode(JSON.stringify({ backed_up_at: new Date().toISOString(), tables }));
    const gz = await new Response(new Blob([body]).stream().pipeThrough(new CompressionStream("gzip"))).arrayBuffer();
    const { error: ue } = await sb.storage.from("hub-backups").upload(`${day}.json.gz`, gz, { contentType: "application/gzip", upsert: true });
    if (ue) throw new Error("upload: " + ue.message);
    const { data: list } = await sb.storage.from("hub-backups").list("", { limit: 200, sortBy: { column: "name", order: "desc" } });
    const old = (list ?? []).filter((f) => /^\d{4}-\d{2}-\d{2}\.json\.gz$/.test(f.name)).slice(KEEP).map((f) => f.name);
    if (old.length) await sb.storage.from("hub-backups").remove(old);
    const counts = Object.fromEntries(Object.entries(tables).map(([k, v]) => [k, v.length]));
    return Response.json({ ok: true, day, bytes: gz.byteLength, raw: body.byteLength, removed: old.length, rows: counts });
  } catch (e) {
    console.error(e);
    return Response.json({ ok: false, error: String((e as Error).message ?? e) }, { status: 500 });
  }
});
