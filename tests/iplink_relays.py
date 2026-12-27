"""Exercise the IP protocol through the three real sshd instances in test_service."""

import asyncio
import contextlib
import errno
import ipaddress
import socket
from types import SimpleNamespace
from unittest.mock import patch

from xsiar import generate_signing_key
from mogra import iplink
from test_iplink import datagrams, packet


async def exercise(profile, work, port):
    work.mkdir()
    with contextlib.ExitStack() as stack:
        client_dev, client_app = datagrams(stack)
        exit_dev, exit_app = datagrams(stack)
        devices = {'client-tun': client_dev, 'exit-tun': exit_dev}
        client_ip, exit_ip = map(ipaddress.ip_address, ('10.77.0.1', '10.77.0.2'))
        def options(interface, local, remote):
            return SimpleNamespace(interface=interface, port=port, local_ip=local,
                                   peer_ip=remote, local_route=[], peer_route=[])
        client_key, exit_key = generate_signing_key(), generate_signing_key()
        ready = asyncio.Event()
        @contextlib.contextmanager
        def device(name):
            if name == 'client-tun':
                ready.set()
            yield devices[name].fileno()
        stack.enter_context(patch.object(iplink, 'attach', device))
        server = asyncio.create_task(iplink.serve(options('exit-tun', exit_ip, client_ip),
                                                  exit_key, client_key.public_key()))
        client = None
        try:
            async with asyncio.timeout(25):
                # Wait for bind without opening the only server connection.
                while True:
                    if server.done():
                        await server
                    with socket.socket() as probe:
                        try:
                            probe.bind(('127.0.0.1', port))
                        except OSError as error:
                            if error.errno == errno.EADDRINUSE:
                                break
                            raise
                    await asyncio.sleep(.03)
                client = asyncio.create_task(iplink.join(options('client-tun', client_ip, exit_ip),
                                                         client_key, exit_key.public_key(), profile, work))
                arrival = asyncio.create_task(ready.wait())
                try:
                    done, _ = await asyncio.wait((client, arrival), return_when=asyncio.FIRST_COMPLETED)
                    if client in done:
                        await client
                    for a, b, src, dst in ((client_app, exit_app, client_ip, exit_ip),
                                            (exit_app, client_app, exit_ip, client_ip)):
                        data = packet(src, dst, 17, b'MOGRA IP over three SSH relays')
                        loop = asyncio.get_running_loop()
                        await loop.sock_sendall(a, data)
                        assert await loop.sock_recv(b, 2048) == data
                finally:
                    arrival.cancel()
                    await asyncio.gather(arrival, return_exceptions=True)
        finally:
            tasks = [t for t in (client, server) if t is not None]
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
