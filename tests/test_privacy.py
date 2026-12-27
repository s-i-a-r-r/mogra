"""Offline boundary checks. No router, browser or external destinations."""
import asyncio
import contextlib
import fcntl
import http.client
import io
import os
import ssl
import tempfile
import threading
import unittest
from http.server import HTTPServer
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from mogra import __main__, automatic, daemon, iplink, native, proxy, sam, site
from xsiar import XsiarError
from xsiar.files import write

MARK = "FAKE-ORCHID-31"
HOST = b"orchid.invalid"
DOMAIN = bytes([len(HOST)]) + HOST


def stream(data):
    r = asyncio.StreamReader()
    r.feed_data(data)
    r.feed_eof()
    return r


class Sink(list):
    write = list.append

    async def drain(self):
        pass

    def close(self):
        pass

    def can_write_eof(self):
        return False


class Boundaries(unittest.IsolatedAsyncioTestCase):
    async def request(self, dest=DOMAIN, kind=3, token=b"room1", cmd=1, down=False, body=b""):
        data = b"\x05\x01\x00" + bytes([5, cmd, 0, kind]) + dest + b"\x01\xbb" + body
        remote, reply = Sink(), Sink()
        peer = stream(b"\x05\x02\x01\x00" + proxy.REPLY)
        with (patch("asyncio.open_connection") as direct,
              patch("socket.getaddrinfo") as dns,
              patch("asyncio.open_unix_connection", return_value=(peer, remote)) as dial):
            if down:
                dial.side_effect = ConnectionRefusedError
            await proxy.relay(stream(data), reply, Path("/fixture"), {}, token, 1)
            direct.assert_not_called()
            dns.assert_not_called()
            if cmd == 1:
                dial.assert_awaited_once_with(Path("/fixture/tor"))
            else:
                dial.assert_not_called()
            self.assertEqual(reply[1][1], 7 if cmd != 1 else int(down))
        return remote

    async def test_routes(self):
        for kind, addr in [(3, DOMAIN), (1, bytes([192, 0, 2, 1])),
                           (4, bytes.fromhex("20010db8" + "00"*11 + "01"))]:
            out = await self.request(addr, kind)
            self.assertEqual(out[2], bytes([5, 1, 0, kind]) + addr + b"\x01\xbb")
        self.assertFalse(await self.request(cmd=3))
        self.assertFalse(await self.request(down=True))

    async def test_scope(self):
        a = (await self.request())[1]
        self.assertEqual(a, (await self.request())[1])
        self.assertNotEqual(a, (await self.request(token=b"room2"))[1])
        self.assertNotEqual(a, (await self.request(b"\x0blab.invalid"))[1])

    async def test_sam(self):
        ids = set()
        for _ in range(2):
            out = Sink()
            r = stream(b"HELLO REPLY RESULT=OK VERSION=3.1\nSESSION STATUS RESULT=OK\n")
            with patch("asyncio.open_connection", return_value=(r, out)) as dial:
                async with sam.session(9999) as sid:
                    ids.add(sid)
                dial.assert_awaited_once_with("127.0.0.1", 9999, limit=12000)
                self.assertIn(b"DESTINATION=TRANSIENT", out[1])
        self.assertEqual(len(ids), 2)
        bad = stream(b"HELLO REPLY RESULT=OK VERSION=3.0\n")
        with patch("asyncio.open_connection", return_value=(bad, Sink())), self.assertRaises(ValueError):
            async with sam.session(9999):
                self.fail()

    async def test_record_delivery(self):
        wire = Sink()
        a, b = native.Channel(None, wire, True), native.Channel(None, Sink(), False)
        transcript = a.hello + b.hello
        a.bind(b.hello, transcript)
        b.bind(a.hello, transcript)
        self.assertEqual(len({k.export_public() for k in a.keys + b.keys}), 4)
        await a.send(b"first")
        await a.send(b"second")
        b.reader = stream(wire[1])
        with self.assertRaises(XsiarError):
            await b.receive()
        b.reader = stream(wire[0] * 2)
        self.assertEqual(await b.receive(), b"first")
        with self.assertRaises(XsiarError):
            await b.receive()
        for data, error in [(wire[1][:-1], asyncio.IncompleteReadError), (bytes(4), ValueError)]:
            b.reader = stream(data)
            with self.assertRaises(error):
                await b.receive()
        self.assertEqual(b.received, 1)

    async def test_metadata_visibility(self):
        output = ssl.MemoryBIO()
        tls = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT).wrap_bio(
            ssl.MemoryBIO(), output, server_hostname=HOST.decode())
        with self.assertRaises(ssl.SSLWantReadError):
            tls.do_handshake()
        hello = output.read()
        sent = b"".join((await self.request(body=hello))[3:])
        self.assertEqual(sent, hello)
        self.assertIn(HOST, sent)
        headers = f"GET / HTTP/1.1\r\nHost: orchid.invalid\r\nCookie: id={MARK}\r\nUser-Agent: {MARK}\r\n\r\n".encode()
        plain = Sink()
        await proxy.copy(stream(headers), plain)
        self.assertEqual(plain, [headers])
        self.assertFalse((await self.request(body=headers))[3:])

    async def test_router_startup(self):
        def start(*args, **kw):
            if hasattr(kw["stderr"], "write"):
                kw["stderr"].write(MARK.encode())
            return SimpleNamespace(returncode=1)

        is_dir = Path.is_dir
        with (tempfile.TemporaryDirectory() as tmp,
              patch.dict(os.environ, {"HOME": tmp, "XDG_STATE_HOME": tmp, MARK: MARK}),
              patch.object(Path, "is_dir", lambda p: p.name == "reseed" or is_dir(p)),
              patch.object(automatic, "executable", side_effect=lambda x: x),
              patch.object(automatic, "stop_process", new_callable=AsyncMock) as stop,
              patch("asyncio.create_subprocess_exec", side_effect=start) as launch):
            with self.assertRaisesRegex(ValueError, "startup failed") as err:
                async with automatic.routers("demo", Path(tmp), asyncio.Event()):
                    self.fail()
            self.assertEqual(stop.await_count, 2)
            self.assertEqual(launch.await_count, 2)
            with self.subTest("diagnostics"):
                self.assertNotIn(MARK, str(err.exception))
            for call in launch.await_args_list:
                with self.subTest(router=call.args[0]):
                    self.assertFalse(MARK in call.kwargs.get("env", os.environ))
            self.assertIn("sam.address=127.0.0.1", (Path(tmp)/".i2pd/mogra-demo/managed.conf").read_text())
            site.safe_dir(Path(tmp)/"mogra/demo/tor")

    async def test_pilot_env(self):
        with (patch.dict(os.environ, {"SSH_AUTH_SOCK": "/fixture", MARK: MARK}),
              patch.object(iplink, "ssh_config"), patch("shutil.which", return_value="ssh"),
              patch("asyncio.create_subprocess_exec", side_effect=OSError) as start,
              self.assertRaises(OSError)):
            await iplink.join(SimpleNamespace(port=10001), None, None, {}, Path("/fixture"))
        self.assertIn("env", start.await_args.kwargs)
        self.assertNotIn(MARK, start.await_args.kwargs["env"])

    async def test_router_exit_and_capacity(self):
        from unittest.mock import Mock
        listener = Mock(wait_closed=AsyncMock())
        control = Mock()
        browser = Mock()
        excess = Mock()
        busy = asyncio.Event()

        async def bind(accept, host, port):
            self.assertEqual(host, "127.0.0.1")
            for _ in range(32):
                accept(None, Sink())
            accept(None, excess)
            return listener

        async def hold(*args):
            await busy.wait()

        child = SimpleNamespace(returncode=None, wait=AsyncMock(return_value=1))
        with (tempfile.TemporaryDirectory() as tmp,
              patch.object(Path, "is_socket", return_value=True),
              patch.object(daemon, "relay", side_effect=hold) as relay,
              patch("asyncio.start_server", side_effect=bind),
              patch("asyncio.start_unix_server", side_effect=[browser, control]),
              patch.object(Path, "chmod") as chmod,
              patch("sys.stdout", new=io.StringIO())):
            await asyncio.wait_for(daemon.proxy_loop(
                {"listen_port": 17650, "sites": {}}, Path(tmp), Path(tmp)/"control",
                asyncio.Event(), [child], 9999, []), 3)
        excess.close.assert_called_once()
        self.assertEqual(relay.await_count, 32)
        listener.close.assert_called_once()
        control.close.assert_called_once()
        browser.close.assert_called_once()
        chmod.assert_called_once_with(0o600)

    async def test_concurrent_start(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(daemon, "room_path", return_value=Path(tmp)):
            with (Path(tmp)/"lock").open("a") as f:
                fcntl.flock(f, fcntl.LOCK_EX)
                with self.assertRaisesRegex(ValueError, "already running"):
                    await daemon.serve("demo", b"AUTO 17650")


class Local(unittest.TestCase):
    def test_worker_env(self):
        with (patch.dict(os.environ, {MARK: MARK}), patch("os.umask"),
              patch("subprocess.Popen", side_effect=OSError) as start,
              self.assertRaises(OSError)):
            __main__.launch("demo", b"AUTO 17650")
        self.assertIn("env", start.call_args.kwargs)
        self.assertNotIn(MARK, start.call_args.kwargs["env"])

    def test_file_error(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(__main__.main(["check-profile", str(Path(tmp)/MARK)]), 1)
            self.assertTrue(err.getvalue())
            self.assertNotIn(MARK, err.getvalue())

    def test_private_write(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"site"
            with patch("os.fsync", side_effect=OSError(28, "full")), self.assertRaises(OSError):
                write(path, MARK.encode())
            self.assertFalse(list(path.parent.iterdir()))
            write(path, MARK.encode())
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)

    def test_handbook_origin(self):
        from mogra.demo_origin import Page
        with HTTPServer(("127.0.0.1", 0), Page) as server, contextlib.redirect_stderr(io.StringIO()) as err:
            server.timeout = 3
            worker = threading.Thread(target=server.handle_request)
            worker.start()
            conn = http.client.HTTPConnection(*server.server_address, timeout=3)
            try:
                conn.request("GET", "/?id=" + MARK, headers={"Host": "orchid.invalid"})
                response = conn.getresponse()
                body = response.read()
                headers = str(response.headers)
            finally:
                conn.close()
                worker.join()
            self.assertIn(b"Hello from MOGRA", body)
            with self.subTest("logs"):
                self.assertNotIn(MARK, err.getvalue())
            with self.subTest("banner"):
                self.assertIsNone(response.getheader("Server"))
            for value in (MARK, "orchid.invalid", "127.0.0.1"):
                self.assertNotIn(value, headers + body.decode())
