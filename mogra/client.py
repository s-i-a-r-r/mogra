"""Foreground SOCKS client for existing local routers or a private Linux room."""
import argparse
import asyncio
from contextlib import asynccontextmanager
import re
import secrets
import subprocess
import sys

from .profile import ROOM, check, port
from .proxy import relay


def ports(tor, sam, listen):
    values = [port(tor), port(listen)]
    if sam is not None:
        values.append(port(sam))
    check(len(set(values)) == len(values), "Use different listener, Tor and SAM ports")


def forward(host, uid, room, listen, ssh_port, identity):
    check(re.fullmatch(r"(?:[A-Za-z0-9_][\w.-]*@)?[A-Za-z0-9][A-Za-z0-9.-]*", host, re.ASCII),
          "Expected [user@]hostname or IPv4 address")
    check(type(uid) is int and 0 < uid < 2**32 - 1, "Enter the remote user's numeric UID")
    check(ROOM.fullmatch(room), "Invalid room name")
    # Bind the remote room's owner-only socket, never an unauthenticated LAN proxy.
    target = f"127.0.0.1:{port(listen)}:/tmp/mogra-{uid}/{room}/browser"
    return ["ssh", "-F", "none", "-N", "-T", "-a", "-x",
            "-o", "StrictHostKeyChecking=yes", "-o", "ExitOnForwardFailure=yes",
            "-o", "ServerAliveInterval=15", "-o", "ServerAliveCountMax=2",
            "-p", str(port(ssh_port)), "-L", target,
            *(["-i", identity] if identity else []), host]


@asynccontextmanager
async def listener(tor, sam, listen):
    token = secrets.token_bytes(32)
    active = set()

    def accept(reader, writer):
        if len(active) >= 32:
            writer.close()
            return
        task = asyncio.create_task(relay(reader, writer, None, {}, token, sam, tor_port=tor))
        active.add(task)
        task.add_done_callback(active.discard)

    try:
        async with await asyncio.start_server(accept, "127.0.0.1", listen) as server:
            yield server
    finally:
        for task in active:
            task.cancel()
        await asyncio.gather(*active, return_exceptions=True)


async def serve(tor, sam, listen):
    ports(tor, sam, listen)
    if sam is not None:
        from . import native  # Validate the XSIAR dependency before accepting clients.
    async with listener(tor, sam, listen) as server:
        print(f"Listening at socks5h://127.0.0.1:{listen} · "
              f"local Tor · native sites {'enabled' if sam else 'off'} · Ctrl+C to stop", flush=True)
        await server.serve_forever()


def arguments(parser):
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--tor-port", type=int, help="Local Tor SOCKS port with IsolateSOCKSAuth")
    modes.add_argument("--ssh", help="Forward a Linux room from [user@]host with OpenSSH")
    parser.add_argument("--listen-port", type=int, default=17650)
    parser.add_argument("--sam-port", type=int, help="Local I2P SAM 3.1 port for native sites")
    parser.add_argument("--uid", type=int, help="Remote room owner's numeric Linux UID")
    parser.add_argument("--room")
    parser.add_argument("--identity", help="OpenSSH identity file")
    parser.add_argument("--ssh-port", type=int)


def run(args):
    if args.ssh is not None:
        check(args.sam_port is None, "SAM is managed by the remote room")
        command = forward(args.ssh, args.uid, args.room if args.room is not None else "default",
                          args.listen_port, 22 if args.ssh_port is None else args.ssh_port, args.identity)
        return subprocess.run(command).returncode
    check(all(x is None for x in (args.uid, args.room, args.identity, args.ssh_port)),
          "Room and SSH options require --ssh")
    asyncio.run(serve(args.tor_port, args.sam_port, args.listen_port))
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(prog="mogra-client", description=__doc__)
    arguments(parser)
    try:
        return run(parser.parse_args(argv))
    except KeyboardInterrupt:
        return 130
    except (OSError, ImportError, ValueError) as exc:
        print(str(exc) if isinstance(exc, ValueError) else
              "Client unavailable. Check ports, OpenSSH and optional XSIAR dependencies.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
