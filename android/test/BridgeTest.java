package net.xsiar.mogra;

import java.io.*;
import java.net.*;
import java.util.Arrays;
import java.nio.charset.StandardCharsets;

public final class BridgeTest {
    static void check(boolean ok) { if (!ok) throw new AssertionError(); }
    static void rejects(String host, int port, boolean tor) throws Exception {
        try { Bridge.validate(host, port, tor); throw new AssertionError(host); }
        catch (IOException expected) { }
    }
    public static void main(String[] args) throws Exception {
        String nativeSite = new String(new char[52]).replace('\0','a');
        nativeSite += "." + nativeSite + ".xsmog";
        Bridge.validate(nativeSite, 80, false);
        rejects(nativeSite, 80, true);
        for (String host : Arrays.asList("aa.xsmog", "bad.onion", "127.0.0.1",
                "2130706433", "0x7f000001", "localhost", "bogus..invalid", "a.local", "::1",
                "bad\u0000.invalid", "example.invalid..")) rejects(host, 443, true);
        rejects("marker.invalid", 80, false);
        Bridge.validate("marker.invalid", 443, true);
        try (ServerSocket mock = new ServerSocket(0, 5, Bridge.LOOP);
             Bridge a = new Bridge(true, mock.getLocalPort())) {
            String password = a.password;
            byte[] token = a.token("a.invalid");
            a.close();
            try (
             Bridge b = new Bridge(true, mock.getLocalPort())) {
            check(!password.equals(b.password));
            check(Arrays.equals(a.token("a.invalid"), a.token("a.invalid")));
            check(!Arrays.equals(a.token("a.invalid"), a.token("b.invalid")));
            check(!Arrays.equals(token, b.token("a.invalid")));
            mock.setSoTimeout(3000);
            aTest(b, mock);
            }
        }
    }
    static void aTest(Bridge a, ServerSocket mock) throws Exception {
            Thread peer = new Thread(() -> {
                try (Socket s = mock.accept()) {
                    DataInputStream in = new DataInputStream(s.getInputStream());
                    check(Arrays.equals(Bridge.read(in,3), new byte[]{5,1,2}));
                    s.getOutputStream().write(new byte[]{5,2});
                    check(in.readUnsignedByte() == 1);
                    check(Arrays.equals(Bridge.field(in), "mogra".getBytes(StandardCharsets.US_ASCII)));
                    check(Arrays.equals(Bridge.field(in), a.token("marker.invalid")));
                    s.getOutputStream().write(new byte[]{1,0});
                    check(Arrays.equals(Bridge.read(in,4), new byte[]{5,1,0,3}));
                    check(Arrays.equals(Bridge.field(in), "marker.invalid".getBytes(StandardCharsets.US_ASCII)));
                    check(in.readUnsignedShort()==443);
                    s.getOutputStream().write(new byte[]{5,0,0,1,0,0,0,0,0,0});
                    check(in.read()==-1);
                } catch (Exception ex) { throw new AssertionError(ex); }
            });
            java.util.concurrent.atomic.AtomicBoolean failed = new java.util.concurrent.atomic.AtomicBoolean();
            peer.setUncaughtExceptionHandler((t,e) -> failed.set(true));
            peer.start();
            a.start();
            try (Socket s = new Socket(Bridge.LOOP, Bridge.PORT)) {
                s.setSoTimeout(3000);
                DataOutputStream out = new DataOutputStream(s.getOutputStream());
                DataInputStream in = new DataInputStream(s.getInputStream());
                out.write(new byte[]{5,1,2});
                check(in.readUnsignedShort()==0x502);
                out.writeBytes("\1\5mogra");
                out.writeByte(a.password.length());
                out.writeBytes(a.password);
                check(in.readUnsignedShort()==0x100);
                out.writeBytes("\5\1\0\3\16marker.invalid");
                out.writeShort(443);
                check(Bridge.read(in,10)[1]==0);
                out.writeBytes("GET / ");
                check(in.read()==-1);
            }
            peer.join(5000);
            check(!peer.isAlive() && !failed.get());
        System.out.println("PASS: host policy, session separation, Tor auth, proxy DNS, plaintext refusal");
    }
}
