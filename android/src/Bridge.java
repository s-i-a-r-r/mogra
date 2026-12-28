package net.xsiar.mogra;

import java.io.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.security.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicInteger;
import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;

/** One session. Only the fixed loopback address can reach Socket.connect. */
final class Bridge implements Closeable {
    static final int PORT = 17650;
    static final InetAddress LOOP;
    static {
        try { LOOP = InetAddress.getByAddress(new byte[]{127,0,0,1}); }
        catch (UnknownHostException impossible) { throw new AssertionError(impossible); }
    }
    final boolean tor;
    final int route;
    static final int HTTPS = 1, TOR = 2, ROOM = 3;
    final int port;
    final String password;
    final AtomicInteger opened = new AtomicInteger();
    final AtomicInteger refused = new AtomicInteger();
    private final byte[] key = new byte[32];
    private final Set<Socket> sockets = new HashSet<>();
    private final Semaphore slots = new Semaphore(16);
    private final ScheduledThreadPoolExecutor timers = new ScheduledThreadPoolExecutor(1);
    private final ServerSocket listener;
    volatile boolean closed;

    Bridge(boolean tor, int port) throws IOException {
        this(tor ? TOR : ROOM, port);
    }
    Bridge(int route, int port) throws IOException {
        require(route >= HTTPS && route <= ROOM);
        this.route = route;
        require(port > 0 && port <= 65535 && port != PORT);
        this.port = port;
        this.tor = route == TOR;
        SecureRandom random = new SecureRandom();
        random.nextBytes(key);
        byte[] secret = new byte[12];
        random.nextBytes(secret);
        password = Base64.getUrlEncoder().withoutPadding().encodeToString(secret);
        timers.setRemoveOnCancelPolicy(true);
        listener = new ServerSocket(PORT, 16, LOOP);
    }

    static void require(boolean ok) throws IOException {
        if (!ok) throw new IOException("Request refused");
    }
    static byte[] read(DataInputStream in, int n) throws IOException {
        byte[] value = new byte[n];
        in.readFully(value);
        return value;
    }
    static byte[] field(DataInputStream in) throws IOException {
        int n = in.readUnsignedByte();
        require(n > 0);
        return read(in, n);
    }
    static byte[] ascii(String text) { return text.getBytes(StandardCharsets.US_ASCII); }

    byte[] token(String host) throws IOException {
        try {
            Mac mac = Mac.getInstance("HmacSHA256");
            mac.init(new SecretKeySpec(key, "HmacSHA256"));
            return Base64.getUrlEncoder().withoutPadding().encode(mac.doFinal(ascii(host)));
        } catch (GeneralSecurityException unavailable) { throw new IOException(unavailable); }
    }

    // Return true for the HTTPS-only public route. The upstream checks site identities.
    static boolean validate(String host, int target, boolean tor) throws IOException {
        require(host.length() <= 253 && target > 0);
        String[] labels = host.split("\\.", -1);
        require(labels.length >= 2);
        for (String part : labels)
            require(part.matches("[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"));
        String suffix = labels[labels.length-1];
        if (suffix.equals("onion")) {
            require(labels[labels.length-2].matches("[a-z2-7]{56}"));
            return false;
        }
        if (suffix.equals("xsmog")) {
            require(!tor && labels.length == 3);
            for (int i=0; i<2; i++) require(labels[i].matches("[a-z2-7]{51}[aq]"));
            return false;
        }
        require(target == 443 && suffix.matches("[a-z][a-z0-9-]+")
                && !suffix.matches("local|localhost|internal|i2p|home|arpa"));
        return true;
    }

    synchronized void track(Socket s) throws IOException {
        require(!closed);
        sockets.add(s);
    }
    static void drop(Closeable s) {
        try { s.close(); } catch (IOException ignored) { }
    }
    @Override public synchronized void close() {
        closed = true;
        drop(listener);
        for (Socket s : sockets) drop(s);
        timers.shutdownNow();
    }

    void start() {
        new Thread(() -> {
            try {
                while (!closed) {
                    Socket app = listener.accept();
                    if (!slots.tryAcquire()) {
                        refused.incrementAndGet();
                        drop(app);
                        continue;
                    }
                    new Thread(() -> serve(app), "app").start();
                }
            } catch (IOException lost) {
                close();
            }
        }, "listener").start();
    }

    static void authenticate(DataInputStream in, DataOutputStream out, String password)
            throws IOException {
        require(in.readUnsignedByte()==5);
        boolean offered = false;
        for (byte b : field(in)) if (b == 2) offered = true;
        out.writeShort(offered ? 0x502 : 0x5ff);
        require(offered);
        boolean valid = in.readUnsignedByte()==1 && Arrays.equals(field(in), ascii("mogra"))
                && MessageDigest.isEqual(field(in), ascii(password));
        out.writeShort(valid ? 0x100 : 0x101);
        require(valid);
    }

    void connect(Socket peer, String host, int target) throws IOException {
        peer.connect(new InetSocketAddress(LOOP,port), 4000);
        peer.setSoTimeout(15000);
        DataInputStream in = new DataInputStream(peer.getInputStream());
        DataOutputStream out = new DataOutputStream(peer.getOutputStream());
        out.write(new byte[]{5,1,(byte)(tor ? 2 : 0)});
        require(in.readUnsignedShort() == (tor ? 0x502 : 0x500));
        if (tor) {
            byte[] auth = token(host);
            out.writeBytes("\1\5mogra");
            out.writeByte(auth.length);
            out.write(auth);
            require(in.readUnsignedShort()==0x100);
        }
        out.writeBytes("\5\1\0\3");
        out.writeByte(host.length());
        out.writeBytes(host);
        out.writeShort(target);
        peer.setSoTimeout(180000);
        require(in.readUnsignedShort()==0x500 && in.readUnsignedByte()==0);
        switch(in.readUnsignedByte()) {
            case 1: read(in,4); break;
            case 3: field(in); break;
            case 4: read(in,16); break;
            default: throw new IOException();
        }
        in.readUnsignedShort();
    }

    static void pump(Socket src, Socket dst) throws IOException {
        InputStream in = src.getInputStream();
        OutputStream out = dst.getOutputStream();
        byte[] buf = new byte[16384];
        int n;
        while ((n = in.read(buf)) != -1) out.write(buf,0,n);
        dst.shutdownOutput();
    }

    private void serve(Socket app) {
        Socket peer = new Socket(Proxy.NO_PROXY);
        ScheduledFuture<?> deadline = null;
        try {
            track(app);
            track(peer);
            deadline = timers.schedule(() -> { drop(app); drop(peer); }, 25, TimeUnit.SECONDS);
            DataInputStream in = new DataInputStream(app.getInputStream());
            DataOutputStream out = new DataOutputStream(app.getOutputStream());
            authenticate(in,out,password);
            boolean https;
            try {
                require(Arrays.equals(read(in,4),new byte[]{5,1,0,3}));
                String host = new String(field(in), StandardCharsets.US_ASCII).toLowerCase(Locale.ROOT);
                if (host.endsWith(".")) host = host.substring(0,host.length()-1);
                int target = in.readUnsignedShort();
                https = validate(host,target,tor);
                require(https || route != HTTPS);
                deadline.cancel(false);
                deadline = timers.schedule(() -> { drop(app); drop(peer); }, 205, TimeUnit.SECONDS);
                connect(peer,host,target);
            } catch (IOException rejected) {
                out.write(new byte[]{5,1,0,1,0,0,0,0,0,0});
                throw rejected;
            }
            out.write(new byte[]{5,0,0,1,0,0,0,0,0,0});
            if (https) {
                app.setSoTimeout(20000);
                byte[] h = read(in,6);
                int size = ((h[3]&255)<<8) | (h[4]&255);
                require(h[0]==22 && h[1]==3 && h[2]>=1 && h[2]<=3
                        && size>=1 && size<=16384 && h[5]==1);
                peer.getOutputStream().write(h);
            }
            deadline.cancel(false);
            app.setSoTimeout(300000);
            peer.setSoTimeout(300000);
            opened.incrementAndGet();
            Thread writer = new Thread(() -> {
                try { pump(app,peer); }
                catch (IOException lost) { drop(peer); }
            }, "upload");
            writer.start();
            pump(peer,app);
            writer.join(10000);
        } catch (IOException | RejectedExecutionException e) {
            if (!closed) refused.incrementAndGet();
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        } finally {
            if (deadline!=null) deadline.cancel(false);
            drop(app);
            drop(peer);
            synchronized (this) { sockets.remove(app); sockets.remove(peer); }
            slots.release();
        }
    }
}
