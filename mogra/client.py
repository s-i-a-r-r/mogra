"""Foreground SOCKS client for existing local routers or a private Linux room."""
import argparse
import asyncio
from contextlib import asynccontextmanager
import re
import secrets
import subprocess
import sys

from .profile import check, port
from .proxy import relay


def ports(tor, sam, listen):
    values = [port(tor), port(listen)]
    if sam is not None:
        values.append(port(sam))
    check(len(set(values)) == len(values), "Use different listener, Tor and SAM ports")


def forward(host, remote_port, listen, ssh_port, identity):
    check(re.fullmatch(r"(?:[A-Za-z0-9_][\w.-]*@)?[A-Za-z0-9][A-Za-z0-9.-]*", host, re.ASCII),
          "Expected [user@]hostname or IPv4 address")
    # Both ends stay on loopback. Only the SSH hop crosses the LAN.
    target = f"127.0.0.1:{port(listen)}:127.0.0.1:{port(remote_port)}"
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


async def greeting(listen):
    """Check the SOCKS method reply without naming a destination."""
    async with asyncio.timeout(4):
        reader, writer = await asyncio.open_connection("127.0.0.1", port(listen))
        try:
            writer.write(b"\x05\x01\x00")
            await writer.drain()
            check(await reader.readexactly(2) == b"\x05\x00", "Unexpected SOCKS greeting")
        finally:
            writer.close()


def doctor(listen):
    try:
        asyncio.run(greeting(listen))
    except (OSError, EOFError, ValueError):
        print("SOCKS5 unavailable. Check the local port and room or SSH session.", file=sys.stderr)
        return 1
    print("SOCKS5 answered on loopback. No site requested. Upstream and app routing untested.")
    return 0


def arguments(parser):
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--check", action="store_true", help="Test only the local SOCKS greeting")
    modes.add_argument("--tor-port", type=int, help="Local Tor SOCKS port with IsolateSOCKSAuth")
    modes.add_argument("--ssh", help="Forward a Linux room from [user@]host with OpenSSH")
    parser.add_argument("--listen-port", type=int, default=17650)
    parser.add_argument("--sam-port", type=int, help="Local I2P SAM 3.1 port for native sites")
    parser.add_argument("--remote-port", type=int, help="Remote MOGRA listener (default 17650)")
    parser.add_argument("--identity", help="OpenSSH identity file")
    parser.add_argument("--ssh-port", type=int)


def run(args):
    if args.ssh is not None:
        check(args.sam_port is None, "SAM is managed by the remote room")
        command = forward(args.ssh, 17650 if args.remote_port is None else args.remote_port,
                          args.listen_port, 22 if args.ssh_port is None else args.ssh_port, args.identity)
        return subprocess.run(command).returncode
    check(all(x is None for x in (args.remote_port, args.identity, args.ssh_port)),
          "Remote options require --ssh")
    if args.check:
        check(args.sam_port is None, "Do not supply SAM in check mode")
        return doctor(args.listen_port)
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
