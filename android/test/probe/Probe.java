package net.xsiar.fixture;

import android.app.Activity;
import android.net.*;
import android.os.Bundle;
import android.widget.TextView;
import java.io.*;
import java.net.*;
import java.util.Arrays;

public final class Probe extends Activity {
    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        TextView text = new TextView(this);
        setContentView(text);
        new Thread(() -> {
            try {
                ConnectivityManager cm = getSystemService(ConnectivityManager.class);
                NetworkCapabilities caps = cm.getNetworkCapabilities(cm.getActiveNetwork());
                if (caps==null || !caps.hasTransport(NetworkCapabilities.TRANSPORT_VPN))
                    throw new IOException("VPN missing");
                InetAddress address = InetAddress.getByName("marker.invalid");
                byte[] a = address.getAddress();
                if (a.length!=4 || a[0]!=100 || (a[1]&192)!=64) throw new IOException("Mapping missing");
                try (Socket s = new Socket()) {
                    s.connect(new InetSocketAddress(address,443),6000);
                    s.setSoTimeout(8000);
                    s.getOutputStream().write(new byte[]{22,3,1,0,1,1});
                    byte[] reply=new byte[7];
                    new DataInputStream(s.getInputStream()).readFully(reply);
                    if (!Arrays.equals(reply,"fixture".getBytes("US-ASCII"))) throw new IOException();
                }
                runOnUiThread(() -> text.setText("Marker received"));
            } catch (Exception e) {
                runOnUiThread(() -> text.setText("Probe failed "+e.getClass().getSimpleName()+" step "+e.getStackTrace()[0].getLineNumber()));
            }
        }).start();
    }
}
