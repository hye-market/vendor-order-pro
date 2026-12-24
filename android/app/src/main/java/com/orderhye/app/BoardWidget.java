package com.orderhye.app;

import android.app.PendingIntent;
import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.net.Uri;
import android.view.View;
import android.widget.RemoteViews;

import com.google.androidbrowserhelper.trusted.LauncherActivity;

import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.text.NumberFormat;
import java.util.Locale;

/**
 * 오더혜 업체용 홈 화면 위젯.
 * 위젯 연결 열쇠(앱의 orderhye.github.io/app/widget.html 에서 받음)로 그 업체 숫자만 받아요.
 * 이름·전화·주소는 받지 않아요. 30분마다(갤럭시가 정함) + 새로고침 버튼.
 */
public class BoardWidget extends AppWidgetProvider {
    static final String PREFS = "ohye-widget";
    static final String ACTION_REFRESH = "com.orderhye.app.WIDGET_REFRESH";
    static final String DATA_URL = "https://pderfthftwkemhyxwrzx.supabase.co/functions/v1/ohye-shop-widget?k=";
    static final String APP_URL = "https://orderhye.github.io/app/?src=twa";
    static final String LINK_URL = "https://orderhye.github.io/app/widget.html?src=twa";
    // 혜마켓(운영자 가게, shop hyemarket)은 혜마켓 오더 주소로 — 크롬에서 열어요 (혜마켓 오더 로그인이 크롬에 있어요)
    static final String HYE_URL = "https://hye-market.github.io/order/";
    static final String HYE_LINK_URL = "https://hye-market.github.io/order/widget.html";
    static final int[] ROW_ON = {R.id.on0, R.id.on1, R.id.on2, R.id.on3};
    static final int[] ROW_OFF = {R.id.off0, R.id.off1, R.id.off2, R.id.off3};
    static final String[] ROW_KEY = {"unpaid", "recheck", "parcelWait", "todayOrders"};
    static final boolean[] ROW_WARN = {true, true, true, false};

    @Override
    public void onUpdate(Context ctx, AppWidgetManager mgr, int[] ids) {
        drawAll(ctx);
        fetchAsync(ctx, goAsync());
    }

    @Override
    public void onReceive(Context ctx, Intent intent) {
        if (ACTION_REFRESH.equals(intent.getAction())) {
            fetchAsync(ctx, goAsync());
            return;
        }
        super.onReceive(ctx, intent);
    }

    static SharedPreferences prefs(Context ctx) { return ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE); }

    /** 연결 화면·연결 끊기 뒤에 부름 */
    static void refreshNow(Context ctx) {
        drawAll(ctx);
        Intent i = new Intent(ctx, BoardWidget.class).setAction(ACTION_REFRESH);
        ctx.sendBroadcast(i);
    }

    static void fetchAsync(Context ctx, PendingResult pr) {
        final Context app = ctx.getApplicationContext();
        new Thread(() -> {
            try { fetch(app); } finally { drawAll(app); if (pr != null) pr.finish(); }
        }).start();
    }

    static void fetch(Context ctx) {
        SharedPreferences p = prefs(ctx);
        String key = p.getString("key", "");
        if (key.isEmpty()) return;
        HttpURLConnection c = null;
        try {
            c = (HttpURLConnection) new URL(DATA_URL + Uri.encode(key)).openConnection();
            c.setConnectTimeout(8000);
            c.setReadTimeout(8000);
            c.setRequestProperty("Accept", "application/json");
            int code = c.getResponseCode();
            if (code == 401) { p.edit().putString("state", "relink").apply(); return; }
            if (code != 200) { p.edit().putString("state", "offline").apply(); return; }
            InputStream in = c.getInputStream();
            ByteArrayOutputStream out = new ByteArrayOutputStream();
            byte[] b = new byte[4096];
            int n;
            while ((n = in.read(b)) > 0 && out.size() < 65536) out.write(b, 0, n);
            String body = out.toString("UTF-8");
            new JSONObject(body); // 모양 확인
            p.edit().putString("data", body).putString("state", "ok").putLong("at", System.currentTimeMillis()).apply();
        } catch (Exception e) {
            p.edit().putString("state", "offline").apply();
        } finally {
            if (c != null) c.disconnect();
        }
    }

    static String money(long v) {
        if (v >= 10000) return String.format(Locale.KOREA, "%,.1f만원", Math.round(v / 1000.0) / 10.0).replace(".0만원", "만원");
        return NumberFormat.getInstance(Locale.KOREA).format(v) + "원";
    }

    static PendingIntent openApp(Context ctx, String url, int req) {
        Intent i = new Intent(ctx, LauncherActivity.class).setAction(Intent.ACTION_VIEW).setData(Uri.parse(url))
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        return PendingIntent.getActivity(ctx, req, i, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
    }

    static PendingIntent openBrowser(Context ctx, String url, int req) {
        Intent i = new Intent(Intent.ACTION_VIEW, Uri.parse(url)).addCategory(Intent.CATEGORY_BROWSABLE)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        return PendingIntent.getActivity(ctx, req, i, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
    }

    static void drawAll(Context ctx) {
        AppWidgetManager mgr = AppWidgetManager.getInstance(ctx);
        int[] ids = mgr.getAppWidgetIds(new ComponentName(ctx, BoardWidget.class));
        if (ids == null || ids.length == 0) return;
        RemoteViews v = draw(ctx);
        for (int id : ids) mgr.updateAppWidget(id, v);
    }

    static RemoteViews draw(Context ctx) {
        SharedPreferences p = prefs(ctx);
        RemoteViews v = new RemoteViews(ctx.getPackageName(), R.layout.widget_board);
        Intent r = new Intent(ctx, BoardWidget.class).setAction(ACTION_REFRESH);
        v.setOnClickPendingIntent(R.id.refresh, PendingIntent.getBroadcast(ctx, 1, r, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE));
        String key = p.getString("key", ""), state = p.getString("state", ""), data = p.getString("data", "");
        JSONObject d;
        try { d = new JSONObject(data.isEmpty() ? "{}" : data); } catch (Exception e) { d = new JSONObject(); }
        boolean hye = "hyemarket".equals(d.optString("shop", ""));
        if (key.isEmpty() || "relink".equals(state)) {
            v.setOnClickPendingIntent(R.id.root, hye ? openBrowser(ctx, HYE_LINK_URL, 4) : openApp(ctx, LINK_URL, 2));
            v.setTextViewText(R.id.label, "오더혜 현황판");
            v.setTextViewText(R.id.hero, "연결 필요");
            v.setTextViewTextSize(R.id.hero, android.util.TypedValue.COMPLEX_UNIT_SP, 28);
            v.setTextViewText(R.id.meta, key.isEmpty() ? "눌러서 우리 가게와 연결해요" : "연결이 풀렸어요. 눌러서 다시 연결해요");
            v.setViewVisibility(R.id.rows, View.GONE);
            v.setViewVisibility(R.id.refresh, View.GONE);
            return v;
        }
        v.setOnClickPendingIntent(R.id.root, hye ? openBrowser(ctx, HYE_URL, 5) : openApp(ctx, APP_URL, 3));
        v.setViewVisibility(R.id.refresh, View.VISIBLE);
        if (d.optBoolean("stopped", false)) {
            v.setTextViewText(R.id.label, d.optString("name", "오더혜"));
            v.setTextViewText(R.id.hero, "이용 멈춤");
            v.setTextViewTextSize(R.id.hero, android.util.TypedValue.COMPLEX_UNIT_SP, 28);
            v.setTextViewText(R.id.meta, "오더혜에 문의해 주세요");
            v.setViewVisibility(R.id.rows, View.GONE);
            return v;
        }
        if (!d.has("orders")) {
            v.setTextViewText(R.id.hero, "불러오는 중");
            v.setTextViewTextSize(R.id.hero, android.util.TypedValue.COMPLEX_UNIT_SP, 28);
            v.setTextViewText(R.id.meta, "offline".equals(state) ? "인터넷 연결을 확인해 주세요" : "");
            v.setViewVisibility(R.id.rows, View.GONE);
            return v;
        }
        NumberFormat nf = NumberFormat.getInstance(Locale.KOREA);
        v.setViewVisibility(R.id.rows, View.VISIBLE);
        v.setTextViewText(R.id.label, "출고 지연");
        v.setTextViewTextSize(R.id.hero, android.util.TypedValue.COMPLEX_UNIT_SP, 40);
        v.setTextViewText(R.id.hero, nf.format(d.optLong("late", 0)) + "건");
        long age = System.currentTimeMillis() - p.getLong("at", 0);
        String meta = "매출 " + money(d.optLong("todaySales", 0));
        if ("offline".equals(state) && age > 60 * 60 * 1000L) meta += " · " + (age / 3600000L) + "시간 전";
        v.setTextViewText(R.id.meta, meta);
        for (int i = 0; i < ROW_KEY.length; i++) {
            long n = d.optLong(ROW_KEY[i], 0);
            boolean lit = ROW_WARN[i] && n > 0;
            String t = nf.format(n);
            v.setTextViewText(ROW_ON[i], t);
            v.setTextViewText(ROW_OFF[i], t);
            v.setViewVisibility(ROW_ON[i], lit ? View.VISIBLE : View.GONE);
            v.setViewVisibility(ROW_OFF[i], lit ? View.GONE : View.VISIBLE);
        }
        return v;
    }
}
