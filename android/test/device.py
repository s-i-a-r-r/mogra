"""Exercise a disposable emulator against a loopback room fixture. Never print secrets."""
import concurrent.futures
import re
import socket
import ssl
import subprocess
import time
import xml.etree.ElementTree as ET


def adb(*args):
    return subprocess.check_output(["adb", "shell", *map(str, args)], timeout=20)


def find(pattern, tap=False):
    root = ET.Element("hierarchy")
    for attempt in range(4):
        # A transition can make uiautomator return success without writing
        # a hierarchy. Retry the read only. Never reuse an earlier screen.
        path = "/data/local/tmp/ui.xml"
        adb("rm", "-f", path)
        try:
            adb("uiautomator", "dump", path)
            root = ET.fromstring(adb("cat", path))
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired, ET.ParseError):
            if attempt == 3:
                raise
            time.sleep(1)
            continue
        finally:
            adb("rm", "-f", path)
        for item in root.iter("node"):
            value = item.get("text", "")
            if re.fullmatch(pattern, value):
                if tap:
                    x, y, u, v = map(int, re.findall(r"\d+", item.get("bounds")))
                    adb("input", "tap", (x+u)//2, (y+v)//2)
                return value
        time.sleep(.5)
    print("Focused packages", sorted({n.get("package","") for n in root.iter("node")}))
    print("Visible status", [i.get("text","") for i in root.iter("node") if re.match(r"^(Probe failed|VPN |Upstream |Checking|Stopped|Listening|Start proxy|Stop proxy|Connection request|Allow|OK|Show password|Check connection|Port 17650)",i.get("text",""))])
    raise AssertionError("Missing UI state: " + pattern)


def exact(sock, n):
    result = b""
    while len(result) < n:
        data = sock.recv(n-len(result))
        if not data:
            raise EOFError
        result += data
    return result


def room(server, probe_only=False):
    for probe in ((True,) if probe_only else (True, False)):
        with server.accept()[0] as s:
            s.settimeout(10)
            assert exact(s, 3) == b"\x05\x01\x00"
            s.sendall(b"\x05\x00")
            if not probe:
                assert exact(s, len(request)) == request
                s.sendall(ok)
                assert exact(s, 6) == marker
                s.sendall(b"fixture")


def client(password, expected=0):
    s = socket.create_connection(("127.0.0.1", 17650), timeout=6)
    s.sendall(b"\x05\x01\x02")
    assert exact(s, 2) == b"\x05\x02"
    s.sendall(b"\x01\x05mogra" + bytes([len(password)]) + password)
    assert exact(s, 2) == bytes([1, expected])
    return s


request = b"\x05\x01\x00\x03\x0emarker.invalid\x01\xbb"
ok = b"\x05\x00\x00\x01" + bytes(6)
marker = b"\x16\x03\x01\x00\x01\x01"  # prefix fixture only
# Android may report boot completion before keyguard or setup has yielded
# the screen. Acquire the launcher activity before starting socket deadlines.
for attempt in range(3):
    adb("input", "keyevent", "KEYCODE_WAKEUP")
    adb("wm", "dismiss-keyguard")
    adb("am", "start", "-W", "-n", "net.xsiar.mogra/.MainActivity")
    try:
        find("Tor . MOGRA", True)
        break
    except (AssertionError, ET.ParseError):
        if attempt==2:
            raise
        time.sleep(2)
with socket.create_server(("127.0.0.1", 17652)) as listener, concurrent.futures.ThreadPoolExecutor(1) as worker:
    listener.settimeout(55)
    test = worker.submit(room, listener)
    find("Start proxy", True)
    find("Listening")
    find("Show password", True)
    password = find("[A-Za-z0-9_-]{16}").encode()
    find("Hide password", True)
    with client(b"invalid", 1):
        pass
    for bad in (b"\x05\x03\x00\x03", b"\x05\x01\x00\x01", b"\x05\x01\x00\x04", request[:-2]+b"\x00P"):
        with client(password) as s:
            s.sendall(bad)
            assert exact(s, 10)[1] != 0
    with client(password) as s:
        s.sendall(request)
        assert exact(s, 10) == ok
        s.sendall(marker)
        assert exact(s, 7) == b"fixture"
    test.result()
    print("PASS: app install, login, UDP/IP/HTTP refusal, room request and response")
with client(password) as s:
    s.sendall(request)
    assert exact(s, 10)[1] != 0
find("Stop proxy", True)
find("Stopped")
find("Start proxy", True)
find("Upstream unavailable.*")
print("PASS: lost upstream, stop, unavailable startup")

# Restart with a fresh listener. The previous password must fail even though
# the upstream and app addresses have not changed.
with socket.create_server(("127.0.0.1", 17652)) as listener, concurrent.futures.ThreadPoolExecutor(1) as worker:
    listener.settimeout(40)
    probe = worker.submit(room, listener, True)
    find("Start proxy", True)
    find("Listening")
    probe.result()
    with client(password, 1):
        pass
    find("Show password", True)
    new_password = find("[A-Za-z0-9_-]{16}").encode()
    find("Hide password", True)
    if password == new_password:
        raise AssertionError("Session credential reused")
    with client(new_password):
        pass
    find("Stop proxy", True)
    find("Stopped")
    print("PASS: restart refused old credentials and accepted new credentials")


# System traffic can include Android connectivity probes. Close all extra
# requests without logging their names or contacting any destination.
def vpn_room(server):
    server.settimeout(80)
    with server.accept()[0] as s:
        s.settimeout(8)
        assert exact(s, 3) == b"\x05\x01\x00"
        s.sendall(b"\x05\x00")
    deadline = time.monotonic()+90
    while time.monotonic()<deadline:
        with server.accept()[0] as s:
            s.settimeout(5)
            try:
                if exact(s, 3) != b"\x05\x01\x00":
                    continue
                s.sendall(b"\x05\x00")
                head = exact(s, 5)
                if head + exact(s, head[-1]+2) != request:
                    continue
                s.sendall(ok)
            except (OSError, EOFError):
                continue
            ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            ctx.load_cert_chain("build/room.crt", "build/room.key")
            with ctx.wrap_socket(s, server_side=True) as tls:
                expected = b"GET / HTTP/1.0\r\nHost: marker.invalid\r\n\r\n"
                assert exact(tls, len(expected)) == expected
                tls.sendall(b"HTTP/1.0 200 OK\r\nContent-Length: 9\r\n\r\nfixture\r\n")
            return
    raise AssertionError("No fixture request")


def vpn_test(scope, pkg, consent):
    find("Coverage.*", True)
    find(scope, True)
    find(".*"+re.escape(pkg), True)
    if consent:
        # A refused Android VPN prompt must not even probe the room.
        with socket.create_server(("127.0.0.1", 17652)) as idle:
            find("Start proxy", True)
            find("(?i)Cancel|Deny", True)
            find("VPN inactive.*")
            find("Stopped")
            idle.settimeout(1)
            try:
                unexpected, _ = idle.accept()
            except socket.timeout:
                pass
            else:
                unexpected.close()
                raise AssertionError("Upstream contacted without VPN permission")
            print("PASS: VPN consent denied, stopped, no upstream contact")
    with socket.create_server(("127.0.0.1", 17652)) as listener, concurrent.futures.ThreadPoolExecutor(1) as worker:
        test = worker.submit(vpn_room, listener)
        find("Start proxy", True)
        if consent:
            find("OK|Allow", True)
        time.sleep(2)
        find("VPN active")
        adb("am", "force-stop", "net.xsiar.fixture")
        adb("am", "start", "-W", "-n", "net.xsiar.fixture/.Probe")
        find("Marker received")
        test.result()
        adb("am", "start", "-W", "-f", "0x00020000", "-n", "net.xsiar.mogra/.MainActivity")
        find("Stop proxy", True)
        find("Stopped")
        print("PASS:", scope, "VPN, IPv4 and IPv6 default routes, mapped DNS, verified HTTPS, shutdown")


vpn_test("One app", "net.xsiar.fixture", True)
vpn_test("Browser", "net.xsiar.fixture", False)
# The emulator uses adb reverse for its upstream, so Settings stands in
# for a provider app. The independent probe should still be covered.
vpn_test("System-wide", "com.android.settings", False)
