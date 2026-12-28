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
    private Button go, reveal, coverage, choose;
    private LinearLayout setup, address;
    private final Button[] routes=new Button[4];
    private final String[] modes={"Normal HTTPS","HTTPS + MOGRA","Tor","Tor + MOGRA"};
    private final String[] scopes={"Manual SOCKS5","Browser","One app","System-wide"};
    private int route=Bridge.TOR, scope;
    private String pkg="";
    private Intent pending;
    private TextView state, note, key, counts;
    private EditText port;
    private boolean visible;
    private String lastStatus="";
    private final Handler handler = new Handler(Looper.getMainLooper());
    private final Runnable update = new Runnable() {
        public void run() {
            Bridge b=ProxyService.current;
            String status=ProxyService.error+"/"+ProxyService.starting+"/"+(b==null ? "-" : b.opened.get()+"/"+b.refused.get());
            if (!lastStatus.equals(status)) { lastStatus=status; render(); }
            handler.postDelayed(this,500);
        }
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
        for (int i=0;i<4;i+=2) {
            LinearLayout row=group(page,true);
            for (int j=i;j<i+2;j++) {
                final int index=j;
                routes[j]=button(row,modes[j],v -> { if(scope==3 && index!=route) pkg=""; mode(index,index==Bridge.TOR ? 9050 : 17652); });
                routes[j].setTextSize(14);
            }
        }
        coverage=button(page,"",v -> new android.app.AlertDialog.Builder(this)
            .setTitle("Choose coverage").setItems(scopes,(d,i) -> {
                scope=i;
                pkg="";
                render();
                if (i!=0) selectApp();
            }).show());
        choose=button(page,"",v -> selectApp());
        address=group(page,true);
        label(address,"Upstream   127.0.0.1  /  ",16,WHITE);
        port=new EditText(this);
        port.setInputType(InputType.TYPE_CLASS_NUMBER);
        port.setSingleLine(true);
        port.setTextColor(MINT);
        address.addView(port,new LinearLayout.LayoutParams(0,-2,1));
        go=button(page,"Start proxy",v -> toggle());
        setup=group(page,false);
        label(setup,"IN EACH APP    /    SOCKS5",12,GOLD);
        label(setup,"127.0.0.1     •     17650",21,WHITE);
        label(setup,"Use proxy DNS and username mogra.",15,DIM);
        key=label(setup,"",17,WHITE);
        key.setTypeface(Typeface.MONOSPACE);
        reveal=button(setup,"Show password",v -> { visible=!visible; render(); });
        label(page,"VPN modes block unsupported traffic including UDP. Manual mode covers only configured apps. Stopping restores regular networking.",14,GOLD);
        label(page,"Start Tor separately with SOCKS authentication, or forward a private Linux room to this phone. A listening proxy does not verify the route.",14,DIM);
        setContentView(scroll);
        Bridge active=ProxyService.current;
        boolean running=active!=null;
        pkg=running ? ProxyService.pkg : saved==null ? "" : saved.getString("pkg","");
        scope=running ? ProxyService.scope : saved==null ? 0 : saved.getInt("scope");
        mode(running ? active.route : saved==null ? Bridge.TOR : saved.getInt("route"),
                running ? active.port : saved==null ? 9050 : saved.getInt("port"));
    }

    void selectApp() {
        Intent query = scope==1 ? new Intent(Intent.ACTION_VIEW,android.net.Uri.parse("https://marker.invalid"))
                .addCategory(Intent.CATEGORY_BROWSABLE)
                : new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER);
        android.content.pm.PackageManager pm=getPackageManager();
        java.util.TreeMap<String,String> options=new java.util.TreeMap<>();
        for (android.content.pm.ResolveInfo app : pm.queryIntentActivities(query,0)) {
            String name=app.activityInfo.packageName;
            if (!name.equals(getPackageName())) options.put(app.loadLabel(pm)+"  /  "+name,name);
        }
        if (options.isEmpty()) { ProxyService.error="No matching app installed."; render(); return; }
        String[] labels=options.keySet().toArray(new String[0]);
        new android.app.AlertDialog.Builder(this)
                .setTitle(scope==3 ? "Exclude your Tor or SSH app" : "Route this app")
                .setItems(labels,(d,i) -> { pkg=options.get(labels[i]); render(); }).show();
    }
    void mode(int value,int number) {

        route=value;
        port.setText(Integer.toString(number));
        for (int i=0;i<4;i++) {
            paint(routes[i],i==value ? MINT : CARD);
            routes[i].setTextColor(i==value ? BG : DIM);
        }
        if (ProxyService.current==null) ProxyService.error="";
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
            startService(intent.setAction("stop"));
        } else {
            int n=number();
            if (n<1 || n>65535 || n==Bridge.PORT) {
                ProxyService.error="Use port 1–65535, except 17650.";
                render();
                return;
            }
            if (scope!=0 && pkg.isEmpty()) { selectApp(); return; }
            pending=intent.setAction("start").putExtra("route",route).putExtra("port",n)
                    .putExtra("scope",scope).putExtra("pkg",pkg);
            if (scope!=0) {
                Intent consent=android.net.VpnService.prepare(this);
                if (consent!=null) { startActivityForResult(consent,7); return; }
            }
            launch();
        }
    }
    @Override protected void onActivityResult(int request,int result,Intent data) {
        super.onActivityResult(request,result,data);
        if (request==7 && result==RESULT_OK && pending!=null) launch();
        else { pending=null; ProxyService.error="VPN inactive. Press Start to try again."; }
    }
    void launch() {
        try { startForegroundService(pending); }
        catch (RuntimeException e) { ProxyService.error="Android blocked startup. Reopen the app."; }
        pending=null;
    }
    void render() {
        Bridge b=ProxyService.current;
        boolean busy=ProxyService.starting || b!=null;
        if (b==null) visible=false;
        for(Button button:routes) button.setEnabled(!busy);
        coverage.setEnabled(!busy);
        coverage.setText("Coverage   /   "+scopes[scope]+"   ▾");
        paint(coverage,CARD);
        coverage.setTextColor(MINT);
        choose.setEnabled(!busy);
        choose.setText((scope==3 ? "Excluded upstream  /  " : "Use  /  ")+(pkg.isEmpty()?"select app":pkg));
        choose.setTextSize(13);
        paint(choose,GOLD);
        choose.setVisibility(scope==0 || route==0 ? View.GONE : View.VISIBLE);
        coverage.setVisibility(route==0 ? View.GONE : View.VISIBLE);
        address.setVisibility(route==0 ? View.GONE : View.VISIBLE);
        go.setVisibility(route==0 ? View.GONE : View.VISIBLE);
        setup.setVisibility(route!=0 && scope==0 ? View.VISIBLE : View.GONE);
        port.setEnabled(!busy);
        state.setText(!ProxyService.error.isEmpty() && b!=null ? "Check connection" :
                b!=null ? scope==0 ? "Listening" : "VPN active" : busy ? "Checking upstream…" : "Stopped");
        state.setTextColor(b!=null ? MINT : WHITE);
        String[] notes={"MOGRA off. Your regular network and app settings apply.",
                "Room via Tor  /  Public HTTPS only","Local Tor  /  HTTPS and v3 onion",
                "Forwarded room  /  HTTPS, onion and .xsmog"};
        note.setText(!ProxyService.error.isEmpty() ? ProxyService.error : notes[route]);
        counts.setVisibility(b==null ? View.GONE : View.VISIBLE);
        if (b!=null) counts.setText(b.opened.get()+" opened    •    "+b.refused.get()+" failed or refused");
        String action=busy ? "Stop proxy" : "Start proxy";
        if (!action.contentEquals(go.getText())) { go.setText(action); paint(go,busy ? GOLD : MINT); }
        reveal.setVisibility(b==null ? View.GONE : View.VISIBLE);
        reveal.setText(visible ? "Hide password" : "Show password");
        key.setText(visible && b!=null ? b.password : b==null ? "New password on start" : "••••  ••••  ••••  ••••");
    }
    @Override protected void onSaveInstanceState(Bundle out) {
        out.putInt("route",route);
        out.putInt("scope",scope);
        out.putString("pkg",pkg);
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
