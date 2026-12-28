package net.xsiar.mogra;

import android.app.*;
import android.content.Intent;
import android.os.*;
import java.io.*;
import java.net.*;
import java.util.concurrent.*;

public final class ProxyService extends android.net.VpnService {
    static volatile int scope;
    static volatile String pkg = "";
    private Tunnel vpn;
    static volatile Bridge current;
    static volatile boolean starting;
    static volatile String error = "";
    private final ExecutorService worker = Executors.newSingleThreadExecutor();
    private final Handler main = new Handler(Looper.getMainLooper());
    private volatile boolean destroyed;
    private volatile Socket probe;
    private final Runnable monitor = new Runnable() {
        public void run() {
            if (vpn!=null && (!vpn.engine.TProxyIsRunning() || current.closed)) {
                error = "Tunnel stalled. Stop and restart. Close other apps first.";
                return; // retain the TUN route until explicit stop
            }
            if (current != null && current.closed) {
                error = "Listener closed. Start again.";
                endSession();
            } else if (!destroyed) main.postDelayed(this,1000);
        }
    };

    @Override public void onRevoke() {
        main.post(() -> {
            error = "VPN permission ended. Android may use the regular network.";
            endSession();
        });
    }

    @Override public int onStartCommand(Intent intent, int flags, int id) {
        if (intent == null || "stop".equals(intent.getAction())) {
            endSession();
            return START_NOT_STICKY;
        }
        if (destroyed || current != null || starting || !"start".equals(intent.getAction())) return START_NOT_STICKY;
        NotificationManager nm = getSystemService(NotificationManager.class);
        nm.createNotificationChannel(new NotificationChannel("proxy", "Local proxy", NotificationManager.IMPORTANCE_LOW));
        PendingIntent stop = PendingIntent.getService(this, 1,
                new Intent(this, ProxyService.class).setAction("stop"), PendingIntent.FLAG_IMMUTABLE);
        PendingIntent open = PendingIntent.getActivity(this, 2,
                new Intent(this, MainActivity.class), PendingIntent.FLAG_IMMUTABLE);
        startForeground(1, new Notification.Builder(this,"proxy").setSmallIcon(android.R.drawable.ic_lock_lock)
                .setContentTitle("MOGRA Pocket").setContentText("Local proxy session • tap to manage")
                .setContentIntent(open).setOngoing(true)
                .addAction(new Notification.Action.Builder(null,"Stop",stop).build()).build());
        starting = true;
        error = "";
        int route = intent.getIntExtra("route",0);
        boolean tor = route==Bridge.TOR;
        scope = intent.getIntExtra("scope",0);
        pkg = intent.getStringExtra("pkg");
        int port = intent.getIntExtra("port",0);
        worker.execute(() -> {
            try {
                try (Socket s = new Socket(Proxy.NO_PROXY)) {
                    probe = s;
                    if (destroyed) return;
                    s.connect(new InetSocketAddress(Bridge.LOOP,port), 3500);
                    s.setSoTimeout(4000);
                    s.getOutputStream().write(new byte[]{5,1,(byte)(tor ? 2 : 0)});
                    Bridge.require(new DataInputStream(s.getInputStream()).readUnsignedShort()==(tor ? 0x502 : 0x500));
                }
                Bridge bridge = new Bridge(route,port);
                main.post(() -> {
                    if (destroyed) { bridge.close(); return; }
                    current = bridge;
                    bridge.start();
                    if (scope != 0) {
                        try {
                            vpn = new Tunnel(this);
                            vpn.start(new Builder(),bridge,scope,pkg);
                            main.postDelayed(() -> { if (!destroyed) vpn.forget(); },3000);
                        } catch (Exception | LinkageError failure) {
                            error = "VPN failed at "+(vpn==null ? "library" : vpn.stage)
                                    +" ("+failure.getClass().getSimpleName()+").";
                            for (StackTraceElement frame:failure.getStackTrace()) {
                                if (frame.getClassName().startsWith("net.xsiar.mogra")) {
                                    error+=" Step "+frame.getLineNumber();
                                    break;
                                }
                            }
                            endSession();
                            return;
                        }
                    }
                    starting = false;
                    main.post(monitor);
                });
            } catch (IOException | IllegalArgumentException e) {
                main.post(() -> {
                    if (destroyed) return;
                    error = e instanceof BindException ? "Port 17650 is busy. Stop the other proxy."
                        : "Upstream unavailable. Check the mode and SOCKS port.";
                    endSession();
                });
            }
        });
        return START_NOT_STICKY;
    }

    // Android can keep the VPN service bound while its interface is open.
    // Release that interface before asking the system to destroy the service.
    private void endSession() {
        release();
        stopForeground(STOP_FOREGROUND_REMOVE);
        stopSelf();
    }

    private void release() {
        if (destroyed) return;
        destroyed = true;
        main.removeCallbacks(monitor);
        if (probe != null) Bridge.drop(probe);
        worker.shutdownNow();
        if (vpn != null) vpn.close();
        if (current != null) current.close();
        current = null;
        starting = false;
    }

    @Override public void onDestroy() {
        release();
        super.onDestroy();
    }
}
