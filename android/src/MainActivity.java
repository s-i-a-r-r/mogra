package net.xsiar.mogra;

import android.app.Activity;
import android.content.Intent;
import android.graphics.*;
import android.graphics.drawable.GradientDrawable;
import android.os.*;
import android.text.InputType;
import android.view.*;
import android.widget.*;

public final class MainActivity extends Activity {
    static final int BG=0xff081c21, CARD=0xff103337, MINT=0xff78e3c6, GOLD=0xffffcc7d,
            WHITE=0xfff3faf7, DIM=0xffb4cbc9;
    private Button go, tor, room, reveal;
    private TextView state, note, key, counts;
    private EditText port;
    private boolean local=true, visible;
    private final Handler handler = new Handler(Looper.getMainLooper());
    private final Runnable update = new Runnable() {
        public void run() { render(); handler.postDelayed(this,500); }
    };

    int dp(int v) { return Math.round(v*getResources().getDisplayMetrics().density); }
    void paint(View v, int color) {
        GradientDrawable d = new GradientDrawable();
        d.setCornerRadius(dp(16));
        d.setColor(color);
        v.setBackground(d);
    }
    LinearLayout group(LinearLayout parent, boolean row) {
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(row ? LinearLayout.HORIZONTAL : LinearLayout.VERTICAL);
        l.setGravity(Gravity.CENTER_VERTICAL);
        if (parent != null) {
            LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(-1,-2);
            p.topMargin = dp(12);
            parent.addView(l,p);
            if (!row) {
                paint(l,CARD);
                l.setPadding(dp(18),dp(14),dp(18),dp(14));
            }
        }
        return l;
    }
    TextView label(LinearLayout l, String text, int size, int color) {
        TextView t = new TextView(this);
        t.setText(text);
        t.setTextColor(color);
        t.setTextSize(size);
        t.setPadding(0,dp(3),0,dp(3));
        if (size>=21 || size<=12) t.setTypeface(Typeface.DEFAULT_BOLD);
        l.addView(t);
        return t;
    }
    Button button(LinearLayout l, String name, View.OnClickListener action) {
        Button b = new Button(this);
        b.setAllCaps(false);
        b.setText(name);
        b.setTextColor(BG);
        b.setTextSize(16);
        b.setOnClickListener(action);
        paint(b,MINT);
        LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(-1,-2);
        if (l.getOrientation()==LinearLayout.HORIZONTAL) {
            p.width=0;
            p.weight=1;
            p.setMargins(dp(2),0,dp(2),0);
        } else p.topMargin=dp(10);
        l.addView(b,p);
        return b;
    }

    @Override public void onCreate(Bundle saved) {
        super.onCreate(saved);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_SECURE);
        ScrollView scroll = new ScrollView(this);
        scroll.setBackgroundColor(BG);
        scroll.setOnApplyWindowInsetsListener((v,i) -> {
            v.setPadding(0,i.getSystemWindowInsetTop(),0,i.getSystemWindowInsetBottom());
            return i;
        });
        LinearLayout page = group(null,false);
        page.setPadding(dp(20),dp(20),dp(20),dp(24));
        scroll.addView(page);
        LinearLayout title = group(page,true);
        ImageView logo = new ImageView(this);
        logo.setImageResource(R.drawable.jasmine);
        title.addView(logo,dp(44),dp(44));
        label(title,"  MOGRA  /  Pocket",23,WHITE);
        label(page,"ANDROID    •    SELECTED APPS    /    PILOT 01",12,MINT);
        LinearLayout panel = group(page,false);
        state=label(panel,"",26,WHITE);
        note=label(panel,"",15,DIM);
        counts=label(panel,"",14,MINT);
        LinearLayout modes=group(page,true);
        tor=button(modes,"Local Tor",v -> mode(true,9050));
        room=button(modes,"MOGRA room",v -> mode(false,17652));
        LinearLayout address=group(page,true);
        label(address,"Upstream   127.0.0.1  /  ",16,WHITE);
        port=new EditText(this);
        port.setInputType(InputType.TYPE_CLASS_NUMBER);
        port.setSingleLine(true);
        port.setTextColor(MINT);
        address.addView(port,new LinearLayout.LayoutParams(0,-2,1));
        go=button(page,"Start proxy",v -> toggle());
        LinearLayout setup=group(page,false);
        label(setup,"IN EACH APP    /    SOCKS5",12,GOLD);
        label(setup,"127.0.0.1     •     17650",21,WHITE);
        label(setup,"Use proxy DNS and username mogra.",15,DIM);
        key=label(setup,"",17,WHITE);
        key.setTypeface(Typeface.MONOSPACE);
        reveal=button(setup,"Show password",v -> { visible=!visible; render(); });
        label(page,"Only apps configured for this proxy use it. Other traffic, including UDP, can go directly.",14,GOLD);
        label(page,"Start Tor separately with SOCKS authentication, or forward a private Linux room to this phone. A listening proxy does not verify the route.",14,DIM);
        setContentView(scroll);
        Bridge active=ProxyService.current;
        if (active!=null) mode(active.tor,active.port);
        else mode(saved==null || saved.getBoolean("local"), saved==null ? 9050 : saved.getInt("port"));
    }
    void mode(boolean value,int number) {
        local=value;
        port.setText(Integer.toString(number));
        paint(tor,local ? MINT : CARD);
        paint(room,local ? CARD : MINT);
        tor.setTextColor(local ? BG : DIM);
        room.setTextColor(local ? DIM : BG);
        ProxyService.error="";
        render();
    }
    int number() {
        try { return Integer.parseInt(port.getText().toString()); }
        catch (NumberFormatException e) { return 0; }
    }
    void toggle() {
        Intent intent = new Intent(this,ProxyService.class);
        if (ProxyService.current!=null || ProxyService.starting) {
            visible=false;
            stopService(intent);
        } else {
            int n=number();
            if (n<1 || n>65535 || n==Bridge.PORT) {
                ProxyService.error="Use port 1–65535, except 17650.";
                render();
                return;
            }
            try { startForegroundService(intent.putExtra("tor",local).putExtra("port",n)); }
            catch (RuntimeException e) { ProxyService.error="Android blocked startup. Reopen the app."; }
        }
    }
    void render() {
        Bridge b=ProxyService.current;
        boolean busy=ProxyService.starting || b!=null;
        if (b==null) visible=false;
        tor.setEnabled(!busy);
        room.setEnabled(!busy);
        port.setEnabled(!busy);
        state.setText(b!=null ? "Listening" : busy ? "Checking upstream…" : "Stopped");
        state.setTextColor(b!=null ? MINT : WHITE);
        note.setText(!ProxyService.error.isEmpty() ? ProxyService.error : local
                ? "Tor  /  HTTPS and v3 onion" : "Forwarded room  /  HTTPS, onion and .xsmog");
        counts.setVisibility(b==null ? View.GONE : View.VISIBLE);
        if (b!=null) counts.setText(b.opened.get()+" opened    •    "+b.refused.get()+" failed or refused");
        String action=busy ? "Stop proxy" : "Start proxy";
        if (!action.contentEquals(go.getText())) { go.setText(action); paint(go,busy ? GOLD : MINT); }
        reveal.setVisibility(b==null ? View.GONE : View.VISIBLE);
        reveal.setText(visible ? "Hide password" : "Show password");
        key.setText(visible && b!=null ? b.password : b==null ? "New password on start" : "••••  ••••  ••••  ••••");
    }
    @Override protected void onSaveInstanceState(Bundle out) {
        out.putBoolean("local",local);
        out.putInt("port",number());
        super.onSaveInstanceState(out);
    }
    @Override protected void onResume() { super.onResume(); update.run(); }
    @Override protected void onPause() {
        handler.removeCallbacks(update);
        visible=false;
        render();
        super.onPause();
    }
}
