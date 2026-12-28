"""Portable client contract. Only ephemeral loopback fixtures, no live routers."""
import asyncio
import contextlib
import unittest
from unittest.mock import patch

from mogra import client, proxy


class Client(unittest.IsolatedAsyncioTestCase):
    def test_port_policy(self):
        for tor, sam, listener in [(0, None, 17650), (9050, 9050, 17650),
                                   (9050, None, 9050), (9050, 17650, 17650),
                                   (9050, None, 65536)]:
            with self.assertRaises(ValueError):
                client.ports(tor, sam, listener)

    def test_forward_command(self):
        cmd = client.forward("user@192.0.2.1", 17651, 17652, 22, None)
        self.assertIn("127.0.0.1:17652:127.0.0.1:17651", cmd)
        for opt in ("StrictHostKeyChecking=yes", "ExitOnForwardFailure=yes", "-N", "-a"):
            self.assertIn(opt, cmd)
        self.assertNotIn("-D", cmd)
        for host, remote in [("-oFoo", 1), ("bad host", 1), ("fixture", -1), ("test", 65536)]:
            with self.assertRaises(ValueError):
                client.forward(host, remote, 17650, 22, None)

    async def asyncSetUp(self):
        self.seen = asyncio.Queue()
        self.stack = contextlib.AsyncExitStack()
        self.addAsyncCleanup(self.stack.aclose)
        async def tor(reader, writer):
            try:
                if await reader.readexactly(3) != b"\x05\x01\x02":
                    return
                writer.write(b"\x05\x02")
                auth = await reader.readexactly(72)
                writer.write(b"\x01\x00")
                hdr = await reader.readexactly(5)
                dest = await reader.readexactly(hdr[4] + 2)
                writer.write(proxy.REPLY)
                body = await reader.read(6)
                self.seen.put_nowait((auth, hdr + dest, body))
            finally:
                writer.close()
        self.router = await self.stack.enter_async_context(await asyncio.start_server(tor, "127.0.0.1", 0))
        self.tor_port = self.router.sockets[0].getsockname()[1]
        listener = await self.stack.enter_async_context(client.listener(self.tor_port, None, 0))
        self.port = listener.sockets[0].getsockname()[1]

    async def request(self, host=b"one.invalid", cmd=1, port=443, data=b"\x16\x03\x01\x00\x20\x01"):
        async with asyncio.timeout(5):
            r, w = await asyncio.open_connection("127.0.0.1", self.port)
            try:
                w.write(b"\x05\x01\x00" + bytes([5, cmd, 0, 3, len(host)]) + host + port.to_bytes(2, "big"))
                self.assertEqual(await r.readexactly(2), b"\x05\x00")
                result = await r.readexactly(10)
                if not result[1]:
                    w.write(data)
                    await w.drain()
                    await r.read()
                return result[1]
            finally:
                w.close()
                await w.wait_closed()

    async def test_hostname_and_scope(self):
        with patch("socket.getaddrinfo", side_effect=AssertionError("Unexpected DNS")):
            for host in (b"one.invalid", b"one.invalid", b"two.invalid"):
                self.assertEqual(await self.request(host), 0)
        first, again, other = (self.seen.get_nowait() for _ in range(3))
        self.assertEqual(first, again)
        self.assertNotEqual(first[0], other[0])
        self.assertEqual(first[1], b"\x05\x01\x00\x03\x0bone.invalid\x01\xbb")
        self.assertEqual(first[2], b"\x16\x03\x01\x00\x20\x01")

    async def test_refusals(self):
        self.assertEqual(await self.request(cmd=3), 7)
        self.assertEqual(await self.request(port=80), 1)
        self.assertEqual(await self.request(host=b"private.xsmog"), 1)
        self.assertTrue(self.seen.empty())
        self.assertEqual(await self.request(data=b"GET / "), 0)
        self.assertEqual((await self.seen.get())[2], b"")

    async def test_router_loss(self):
        self.router.close()
        await self.router.wait_closed()
        self.assertEqual(await self.request(), 1)
        self.assertTrue(self.seen.empty())

    async def test_doctor(self):
        await client.greeting(self.port)
        self.assertTrue(self.seen.empty())
        async def wrong(reader, writer):
            await reader.readexactly(3)
            writer.write(b"NO")
            await writer.drain()
            writer.close()
        async with await asyncio.start_server(wrong, "127.0.0.1", 0) as fake:
            with self.assertRaises(ValueError):
                await client.greeting(fake.sockets[0].getsockname()[1])
