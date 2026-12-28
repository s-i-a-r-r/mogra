package net.xsiar.mogra;

import android.net.VpnService;
import android.os.ParcelFileDescriptor;
import hev.htproxy.TProxyService;
import java.io.*;

final class Tunnel implements Closeable {
    final TProxyService engine = new TProxyService();
    String stage="app selection";
    private final File config;
    private ParcelFileDescriptor tun;

    Tunnel(VpnService owner) { config = new File(owner.getNoBackupFilesDir(),"session.yml"); }

    void start(VpnService.Builder builder, Bridge b, int scope, String pkg) throws Exception {
        Bridge.require(pkg != null && !pkg.isEmpty());
        if (scope == 3) builder.addDisallowedApplication(pkg);
        else {
            Bridge.require(scope==1 || scope==2);
            builder.addAllowedApplication(pkg);
        }
        // The in-process mapper assigns synthetic IPv4 addresses to DNS names.
        // Literal IP requests and UDP associations are refused at the SOCKS boundary.
        String yaml = "tunnel:\n  mtu: 1500\n"
                + "socks5:\n  address: 127.0.0.1\n  port: " + Bridge.PORT
                + "\n  username: 'mogra'\n  password: '" + b.password + "'\n"
                + "mapdns:\n  address: 198.18.0.2\n  port: 53\n  network: 100.64.0.0\n"
                + "  netmask: 255.192.0.0\n  cache-size: 4096\n"
                + "misc:\n  max-session-count: 64\n  log-file: /dev/null\n  log-level: error\n";
        stage="configuration";
        try (FileOutputStream out = new FileOutputStream(config)) { out.write(Bridge.ascii(yaml)); }
        stage="interface";
        tun = builder.setSession("MOGRA Pocket").setMtu(1500)
                .addAddress("198.18.0.1",30).addRoute("0.0.0.0",0)
                .addAddress("fd62:6d67::1",126).addRoute("::",0)
                .addDnsServer("198.18.0.2").establish();
        Bridge.require(tun!=null);
        stage="engine";
        Bridge.require(engine.TProxyStartService(config.getAbsolutePath(),tun.getFd()));
    }

    void forget() { config.delete(); }
    public void close() {
        engine.TProxyStopService();
        if (tun!=null) Bridge.drop(tun);
        forget();
    }
}
