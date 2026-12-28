"""Disposable Linux integration test. Only a synthetic origin is served."""
import asyncio
from contextlib import suppress
import os
from pathlib import Path
import shutil
import socket
import tempfile

from mogra.browser import command

PROBE = """
import os, socket, shutil
assert shutil.which('which'), "Firefox wrapper dependency unavailable"
assert os.geteuid() != 0
assert [s for _,s in socket.if_nameindex()] == ['lo']
assert not os.path.exists('/etc/resolv.conf')
assert not os.path.exists('/run/systemd/resolve')
for addr in ('192.0.2.1', '2001:db8::1'):
    for kind, port in ((socket.SOCK_DGRAM, 53), (socket.SOCK_DGRAM, 443),
                       (socket.SOCK_STREAM, 53), (socket.SOCK_STREAM, 443)):
        try:
            with socket.socket(socket.AF_INET6 if ':' in addr else socket.AF_INET, kind) as s:
                s.settimeout(1)
                s.connect((addr, port))
        except OSError as exc:
            assert exc.errno in (97, 99, 101, 113), exc
        else:
            raise AssertionError("unexpected direct route")
"""

PAGE = b"""<!DOCTYPE html><title>Local fixture</title>
<script>
let ok = !('RTCPeerConnection' in window) &&
  !document.createElement('canvas').getContext('webgl') &&
  !document.cookie.includes('orchid') &&
  new Date().getTimezoneOffset() === 0;
document.cookie = "orchid=fixture;path=/";
fetch(ok ? '/pass' : '/fail');
</script>"""


async def main():
    firefox = shutil.which('firefox') or shutil.which('firefox-esr')
    assert firefox
    assert {name for _, name in socket.if_nameindex()} == {"lo"}
    result = asyncio.Queue()

    async def proxy(reader, writer):
        try:
            async with asyncio.timeout(10):
                v, n = await reader.readexactly(2)
                if v != 5 or 0 not in await reader.readexactly(n):
                    return
                writer.write(b"\x05\x00")
                if await reader.readexactly(4) != b"\x05\x01\x00\x03":
                    return
                host = await reader.readexactly((await reader.readexactly(1))[0])
                port = int.from_bytes(await reader.readexactly(2), 'big')
                if host != b"orchid.test" or port != 80:
                    writer.write(b"\x05\x05\x00\x01" + bytes(6))
                    await writer.drain()
                    return
                writer.write(b"\x05\x00\x00\x01" + bytes(6))
                req = await reader.readuntil(b"\r\n\r\n")
                path = req.split()[1]
                if path == b"/":
                    print("Fixture received the synthetic hostname through SOCKS5.", flush=True)
                if path in (b"/pass", b"/fail"):
                    result.put_nowait(path == b"/pass")
                body = PAGE if path == b"/" else b""
                writer.write(b"HTTP/1.1 200 OK\r\nContent-Type: text/html\r\n"
                             b"Connection: close\r\nContent-Length: " + str(len(body)).encode()
                             + b"\r\n\r\n" + body)
                await writer.drain()
        except (EOFError, OSError, TimeoutError):
            pass
        finally:
            writer.close()

    with tempfile.TemporaryDirectory() as tmp:
        endpoint = Path(tmp)/'browser'
        async with await asyncio.start_unix_server(proxy, endpoint):
            cmd = command(endpoint, firefox, None)
            if os.geteuid() == 0:
                # Only the disconnected CI fixture provisions namespaces as admin.
                # Map a non-root identity for both the probe and the browser.
                # The mapped fixture user has no access to the checkout home.
                # Stage only the helper beside the temporary gateway.
                source = cmd.index('/session.py') - 1
                cmd[source] = shutil.copyfile(cmd[source], str(Path(tmp)/'session.py'))
                cmd[1:1] = ["--uid", "1000", "--gid", "1000"]
            if Path(firefox).resolve().is_relative_to('/opt'):
                i = cmd.index('--')
                cmd[i:i] = ['--ro-bind', '/opt', '/opt']
            probe = cmd[:cmd.index('/session.py', cmd.index('--'))] + ['-c', PROBE]
            proc = await asyncio.create_subprocess_exec(*probe)
            assert await proc.wait() == 0
            print('Loopback only. No external UDP or TCP route for IPv4 or IPv6.', flush=True)
            app = await asyncio.create_subprocess_exec(
                *cmd[:-1], "--app", "/usr/bin/curl", "-fsS", "--max-time", "8",
                "http://orchid.test/", stdout=asyncio.subprocess.PIPE)
            page, _ = await asyncio.wait_for(app.communicate(), 12)
            assert app.returncode == 0 and page == PAGE, "Isolated app failed to use SOCKS"
            print("Isolated curl received the exact synthetic page via SOCKS.")
            for _ in range(2):
                proc = await asyncio.create_subprocess_exec(
                    *cmd, '-headless', 'http://orchid.test/')
                response = asyncio.create_task(result.get())
                exited = asyncio.create_task(proc.wait())
                try:
                    done, _ = await asyncio.wait((response, exited), timeout=40,
                                                 return_when=asyncio.FIRST_COMPLETED)
                    if response not in done:
                        if exited in done:
                            raise RuntimeError(f"Firefox exited before page check (exit {exited.result()})")
                        raise TimeoutError("Firefox page did not report a result")
                    assert response.result(), 'Browser exposure check failed'
                finally:
                    response.cancel()
                    await asyncio.gather(response, return_exceptions=True)
                    with suppress(ProcessLookupError):
                        proc.terminate()
                    await asyncio.wait_for(exited, 10)
        print('Two Firefox launches delivered the hostname to SOCKS. Cookie, WebRTC, timezone and WebGL checks passed.')


if __name__ == '__main__':
    asyncio.run(main())
