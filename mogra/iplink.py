"""Point-to-point IP pilot using a signed three-relay route and pinned XSIAR peers."""

import argparse
import asyncio
import contextlib
import fcntl
import getpass
import ipaddress
import os
from pathlib import Path
import re
import shutil
import socket
import struct
import sys
import tempfile

from xsiar.files import read
from xsiar.keystore import unlock
from xsiar.sign import HybridSigningKey, HybridVerifyKey, SIG_LEN

from .native import Channel, HELLO
from .profile import check, parse, port, ssh_config

PROTOCOL = b"MOGRA/ip-pilot/1\0"
MTU = 1280
TUNSETIFF = 0x400454CA  # Linux if_tun.h
IFF_TUN_NO_PI = 0x1001


async def authenticate(reader, writer, signer, trusted_peer, client):
    """Sign both ephemeral hellos, both enrolled identities and the endpoint role."""
    channel = Channel(reader, writer, client)
    async with asyncio.timeout(15):
        writer.write(PROTOCOL + channel.hello)
        await writer.drain()
        check(await reader.readexactly(len(PROTOCOL)) == PROTOCOL, "Unexpected IP protocol")
        peer_hello = await reader.readexactly(HELLO)
        local = signer.export_public() + channel.hello
        remote = trusted_peer.export_public() + peer_hello
        transcript = PROTOCOL + (local + remote if client else remote + local)
        writer.write(signer.sign(channel.local_role + transcript))
        await writer.drain()
        trusted_peer.verify(await reader.readexactly(SIG_LEN), channel.peer_role + transcript)
        channel.bind(peer_hello, transcript)
    return channel


def permitted(packet, source, destination, source_routes=(), destination_routes=()):
    if not 0 < len(packet) <= MTU or source.version != destination.version:
        return False
    if packet[0] >> 4 != source.version:
        return False
    if source.version == 4:
        head = (packet[0] & 15) * 4
        if not (20 <= head <= len(packet) and int.from_bytes(packet[2:4], 'big') == len(packet)):
            return False
        src, dst = ipaddress.IPv4Address(packet[12:16]), ipaddress.IPv4Address(packet[16:20])
    else:
        if len(packet) < 40 or int.from_bytes(packet[4:6], 'big') + 40 != len(packet):
            return False
        src, dst = ipaddress.IPv6Address(packet[8:24]), ipaddress.IPv6Address(packet[24:40])
    return ((src == source or any(src in net for net in source_routes))
            and (dst == destination or any(dst in net for net in destination_routes)))


@contextlib.contextmanager
def attach(name):
    check(re.fullmatch(r'[A-Za-z0-9_-]{1,15}', name), "Expected a preconfigured TUN interface name")
    socket.if_nametoindex(name)
    fd = os.open('/dev/net/tun', os.O_RDWR | os.O_NONBLOCK | os.O_CLOEXEC)
    try:
        fcntl.ioctl(fd, TUNSETIFF, struct.pack('16sH22x', name.encode(), IFF_TUN_NO_PI))
        yield fd
    finally:
        os.close(fd)


async def packet_io(fd, packet=None):
    loop = asyncio.get_running_loop()
    wait = loop.create_future()
    def ready():
        if not wait.done():
            wait.set_result(None)
    if packet is None:
        loop.add_reader(fd, ready)
        try:
            await wait
            return os.read(fd, MTU + 1)
        finally:
            loop.remove_reader(fd)
    while True:
        try:
            check(os.write(fd, packet) == len(packet), "Partial TUN write")
            return
        except BlockingIOError:
            wait = loop.create_future()
            loop.add_writer(fd, ready)
            try:
                await wait
            finally:
                loop.remove_writer(fd)


async def bridge(channel, fd, local, remote, local_routes=(), peer_routes=()):
    async def send():
        while True:
            packet = await packet_io(fd)
            check(packet, "Packet device closed")
            if permitted(packet, local, remote, local_routes, peer_routes):
                await channel.send(packet)
    async def receive():
        while True:
            packet = await channel.receive()
            check(permitted(packet, remote, local, peer_routes, local_routes), "Invalid IP packet or peer address")
            await packet_io(fd, packet)
    async with asyncio.TaskGroup() as tasks:
        tasks.create_task(send())
        tasks.create_task(receive())


async def serve(args, signer, peer):
    active = None
    async def accept(reader, writer):
        nonlocal active
        if active is not None:
            writer.close()
            return
        active = asyncio.current_task()
        try:
            channel = await authenticate(reader, writer, signer, peer, False)
            with attach(args.interface) as fd:
                await channel.send(b"READY")
                await bridge(channel, fd, args.local_ip, args.peer_ip, args.local_route, args.peer_route)
        except (OSError, ValueError, EOFError, TimeoutError, ExceptionGroup):
            print("IP peer disconnected or refused", file=sys.stderr)
        finally:
            writer.close()
            active = None
    server = await asyncio.start_server(accept, '127.0.0.1', args.port)
    try:
        async with server:
            print(f"IP peer listening on loopback port {args.port}", flush=True)
            await server.serve_forever()
    finally:
        if active:
            active.cancel()
            await asyncio.gather(active, return_exceptions=True)


async def join(args, signer, peer, profile, directory):
    executable = shutil.which('ssh', path=os.defpath)
    check(executable and os.environ.get('SSH_AUTH_SOCK'), "A loaded SSH agent is required")
    ssh_config(profile, directory)
    proc = await asyncio.create_subprocess_exec(
        executable, '-F', str(directory / 'ssh.conf'), '-T', '-J', 'entry,middle',
        '-W', f'127.0.0.1:{args.port}', 'exit', stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL,
        env={"SSH_AUTH_SOCK": os.environ["SSH_AUTH_SOCK"], "PATH": os.defpath,
             "SHELL": "/bin/sh", "LC_ALL": "C"})
    try:
        channel = await authenticate(proc.stdout, proc.stdin, signer, peer, True)
        async with asyncio.timeout(15):
            check(await channel.receive() == b'READY', "Remote TUN attachment failed")
        with attach(args.interface) as fd:
            print("IP link ready", flush=True)
            await bridge(channel, fd, args.local_ip, args.peer_ip, args.local_route, args.peer_route)
    finally:
        proc.stdin.close()
        if proc.returncode is None:
            with contextlib.suppress(ProcessLookupError):
                proc.terminate()
        try:
            await asyncio.wait_for(proc.wait(), 5)
        except TimeoutError:
            with contextlib.suppress(ProcessLookupError):
                proc.kill()
            await proc.wait()


def arguments(ops):
    net = ops.add_parser('network', help='Operate an experimental private three-relay IP link')
    roles = net.add_subparsers(dest='role', required=True)
    for role in ('join', 'serve'):
        cmd = roles.add_parser(role)
        cmd.add_argument('--interface', required=True)
        cmd.add_argument('--local-ip', type=ipaddress.ip_address, required=True)
        cmd.add_argument('--peer-ip', type=ipaddress.ip_address, required=True)
        cmd.add_argument('--local-route', action='append', default=[], type=ipaddress.ip_network,
                         help='Additional prefix on the local side; repeatable')
        cmd.add_argument('--peer-route', action='append', default=[], type=ipaddress.ip_network,
                         help='Additional prefix reachable on the peer side; repeatable')
        cmd.add_argument('--identity', type=Path, required=True, help='Local XSIAR .xsign file')
        cmd.add_argument('--peer-key', type=Path, required=True, help='Enrolled peer .xverify file')
        cmd.add_argument('--identity-passphrase-file', type=Path)
        cmd.add_argument('--port', type=int, default=17760)
        if role == 'join':
            cmd.add_argument('packet', type=Path)
            cmd.add_argument('--room', default='default')
            cmd.add_argument('--trust', type=Path, required=True)
            cmd.add_argument('--key', type=Path, action='append', required=True)
            cmd.add_argument('--passphrase-file', type=Path)
            cmd.add_argument('--factor-file', type=Path)


def run(args):
    from .__main__ import unlock as open_profile
    from .daemon import room_path
    port(args.port)
    check(args.local_ip.version == args.peer_ip.version and args.local_ip != args.peer_ip,
          "Use two distinct endpoint addresses in the same IP family")
    check(all(net.version == args.local_ip.version for net in args.local_route + args.peer_route),
          "Route prefixes must match the tunnel address family")
    phrase = (read(args.identity_passphrase_file, 16384, private=True).decode().rstrip('\r\n')
              if args.identity_passphrase_file else getpass.getpass('IP signing key passphrase: '))
    signer = unlock(read(args.identity, private=True), phrase)
    check(isinstance(signer, HybridSigningKey), "Expected an XSIAR signing identity")
    peer = HybridVerifyKey.load(read(args.peer_key))
    check(signer.export_public() != peer.export_public(), "Use separate endpoint identities")
    if args.role == 'serve':
        asyncio.run(serve(args, signer, peer))
    else:
        state = room_path(args.room)
        profile = parse(open_profile(args, state))
        with tempfile.TemporaryDirectory(dir=state) as work:
            asyncio.run(join(args, signer, peer, profile, Path(work)))
