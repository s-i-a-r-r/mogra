"""Test packet boundaries and XSIAR peer authentication with loopback packet devices."""

import asyncio
import contextlib
import ipaddress
import os
import socket
import unittest

from xsiar import generate_signing_key
from mogra import iplink


def packet(source, destination, protocol, payload):
    if source.version == 4:
        return (b'\x45\x00' + (20 + len(payload)).to_bytes(2, 'big') + bytes(4)
                + bytes((64, protocol)) + bytes(2) + source.packed + destination.packed + payload)
    return (b'\x60\x00\x00\x00' + len(payload).to_bytes(2, 'big') + bytes((protocol, 64))
            + source.packed + destination.packed + payload)


def datagrams(stack):
    pair = [stack.enter_context(socket.socket(socket.AF_INET, socket.SOCK_DGRAM)) for _ in range(2)]
    for s in pair:
        s.bind(('127.0.0.1', 0))
        s.setblocking(False)
    for s, peer in (pair, reversed(pair)):
        s.connect(peer.getsockname())
    return pair


class IPLink(unittest.IsolatedAsyncioTestCase):
    async def exercise(self, family, wrong_peer=False):
        a, b = [ipaddress.ip_address(x) for x in (
            ('10.77.0.1', '10.77.0.2') if family == 4 else ('fd00::1', 'fd00::2'))]
        client, exit_key = generate_signing_key(), generate_signing_key()
        loop = asyncio.get_running_loop()
        finished = loop.create_future()
        with contextlib.ExitStack() as stack:
            dev_a, app_a = datagrams(stack)
            dev_b, app_b = datagrams(stack)

            async def server(reader, writer):
                try:
                    link = await iplink.authenticate(reader, writer, exit_key, client.public_key(), False)
                    await iplink.bridge(link, dev_b.fileno(), b, a)
                except (ValueError, EOFError, OSError, ExceptionGroup):
                    pass
                finally:
                    writer.close()
                    finished.set_result(None)

            listener = await asyncio.start_server(server, '127.0.0.1', 0)
            async with listener, asyncio.timeout(10):
                reader, writer = await asyncio.open_connection(*listener.sockets[0].getsockname())
                try:
                    if wrong_peer:
                        with self.assertRaises(ValueError):
                            await iplink.authenticate(reader, writer, client, generate_signing_key().public_key(), True)
                        return
                    link = await iplink.authenticate(reader, writer, client, exit_key.public_key(), True)
                    task = asyncio.create_task(iplink.bridge(link, dev_a.fileno(), a, b))
                    try:
                        for proto in (6, 17, 1 if family == 4 else 58):
                            for src,dst,one,two in ((a,b,app_a,app_b),(b,a,app_b,app_a)):
                                body = packet(src,dst,proto,os.urandom(1240))
                                await loop.sock_sendall(one, body)
                                self.assertEqual(await loop.sock_recv(two, 1281), body)
                    finally:
                        task.cancel()
                        await asyncio.gather(task, return_exceptions=True)
                finally:
                    writer.close()
                    await writer.wait_closed()
                    await finished

    async def test_ipv4(self):
        await self.exercise(4)

    async def test_ipv6(self):
        await self.exercise(6)

    async def test_unenrolled_identity(self):
        await self.exercise(4, True)

    def test_address_and_size_policy(self):
        a,b=map(ipaddress.ip_address, ('10.77.0.1','10.77.0.2'))
        frame=packet(a,b,17,b'data')
        for bad in (frame[:-1], frame+bytes(1500), packet(b,a,17,b'data'), b''):
            self.assertFalse(iplink.permitted(bad,a,b))

    def test_selected_exit_prefix(self):
        local, peer, service = map(ipaddress.ip_address, ('10.77.0.1', '10.77.0.2', '192.0.2.1'))
        routed = (ipaddress.ip_network('192.0.2.0/24'),)
        query = packet(local, service, 17, b'query')
        reply = packet(service, local, 17, b'reply')
        self.assertFalse(iplink.permitted(query, local, peer))
        self.assertTrue(iplink.permitted(query, local, peer, (), routed))
        self.assertTrue(iplink.permitted(reply, peer, local, routed, ()))
        self.assertFalse(iplink.permitted(reply, peer, local, (), routed))
