// JNI entry points registered by the pinned hev-socks5-tunnel library.
package hev.htproxy;

public final class TProxyService {
    static { System.loadLibrary("hev-socks5-tunnel"); }
    public native boolean TProxyStartService(String configYaml, int fd);
    public native boolean TProxyStopService();
    public native boolean TProxyIsRunning();
    public native long[] TProxyGetStats();
}
