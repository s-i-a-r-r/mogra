package net.xsiar.fixture;

import android.app.Activity;
import android.net.*;
import android.os.Bundle;
import android.widget.TextView;
import java.io.*;
import java.net.*;
import java.security.KeyStore;
import java.security.cert.CertificateFactory;
import javax.net.ssl.*;

public final class Probe extends Activity {
    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        TextView text = new TextView(this);
        setContentView(text);
        new Thread(() -> {
            try {
                ConnectivityManager cm = getSystemService(ConnectivityManager.class);
                Network network = cm.getActiveNetwork();
                NetworkCapabilities caps = cm.getNetworkCapabilities(network);
                if (caps==null || !caps.hasTransport(NetworkCapabilities.TRANSPORT_VPN))
                    throw new IOException("VPN missing");
                LinkProperties links = cm.getLinkProperties(network);
                if (links == null) throw new IOException("VPN routes missing");
                boolean ipv4 = false, ipv6 = false;
                for (RouteInfo route : links.getRoutes()) {
                    if (!route.isDefaultRoute()) continue;
                    InetAddress destination = route.getDestination().getAddress();
                    ipv4 |= destination instanceof Inet4Address;
                    ipv6 |= destination instanceof Inet6Address;
                }
                if (!ipv4 || !ipv6 || links.getDnsServers().size() != 1 ||
                        !"198.18.0.2".equals(links.getDnsServers().get(0).getHostAddress()))
                    throw new IOException("Unexpected VPN routes or DNS");
                InetAddress address = InetAddress.getByName("marker.invalid");
                byte[] a = address.getAddress();
                if (a.length!=4 || a[0]!=100 || (a[1]&192)!=64) throw new IOException("Mapping missing");
                try (Socket s = new Socket()) {
                    s.connect(new InetSocketAddress(address,443),6000);
                    s.setSoTimeout(8000);
                    KeyStore trust = KeyStore.getInstance(KeyStore.getDefaultType());
                    trust.load(null, null);
                    try (InputStream in=getAssets().open("room.crt")) {
                        trust.setCertificateEntry("room",CertificateFactory.getInstance("X.509").generateCertificate(in));
                    }
                    TrustManagerFactory tm=TrustManagerFactory.getInstance(TrustManagerFactory.getDefaultAlgorithm());
                    tm.init(trust);
                    SSLContext ctx=SSLContext.getInstance("TLS");
                    ctx.init(null,tm.getTrustManagers(),null);
                    try (SSLSocket tls=(SSLSocket)ctx.getSocketFactory().createSocket(s,"marker.invalid",443,true)) {
                        SSLParameters params=tls.getSSLParameters();
                        params.setEndpointIdentificationAlgorithm("HTTPS");
                        tls.setSSLParameters(params);
                        tls.startHandshake();
                        tls.getOutputStream().write("GET / HTTP/1.0\r\nHost: marker.invalid\r\n\r\n".getBytes("US-ASCII"));
                        BufferedReader lines=new BufferedReader(new InputStreamReader(tls.getInputStream(),"US-ASCII"));
                        if (!"HTTP/1.0 200 OK".equals(lines.readLine()) ||
                                !"Content-Length: 9".equals(lines.readLine()) ||
                                !"".equals(lines.readLine()) || !"fixture".equals(lines.readLine()))
                            throw new IOException("Unexpected HTTPS reply");
                    }
                }
                runOnUiThread(() -> text.setText("Marker received"));
            } catch (Exception e) {
                runOnUiThread(() -> text.setText("Probe failed "+e.getClass().getSimpleName()+" step "+e.getStackTrace()[0].getLineNumber()));
            }
        }).start();
    }
}
