package com.orderhye.app;

import android.app.Activity;
import android.net.Uri;
import android.os.Bundle;
import android.widget.Toast;

/**
 * orderhye://widget?k=열쇠 → 위젯에 우리 가게 연결 (widget.html 의 「위젯 연결하기」가 엶)
 * orderhye://widget?off=1 → 연결 끊기
 */
public class WidgetLinkActivity extends Activity {
    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        Uri u = getIntent() != null ? getIntent().getData() : null;
        String msg = "위젯 연결 주소가 맞지 않아요";
        if (u != null && "orderhye".equals(u.getScheme()) && "widget".equals(u.getHost())) {
            String k = u.getQueryParameter("k");
            if ("1".equals(u.getQueryParameter("off"))) {
                BoardWidget.prefs(this).edit().clear().apply();
                msg = "위젯 연결을 끊었어요";
            } else if (k != null && k.matches("^ow[0-9a-f]{64}$")) {
                BoardWidget.prefs(this).edit().clear().putString("key", k).apply();
                msg = "위젯이 우리 가게와 연결됐어요. 홈 화면에 「오더혜 현황판」 위젯을 놓아 주세요";
            }
        }
        Toast.makeText(this, msg, Toast.LENGTH_LONG).show();
        BoardWidget.refreshNow(this);
        finish();
    }
}
