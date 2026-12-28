"""MOGRA service lifecycle."""

import argparse
import asyncio
import os
import select
import subprocess
import sys
import tempfile
from pathlib import Path

from .daemon import control, room_path, serve
from .profile import ROOM, check, parse, port

LIMIT = 65536


def bounded(path, limit):
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    check(len(data) <= limit, "File exceeds the profile size limit")
    return data


def unlock(args, state):
    from xsiar.cli import main as xsiar

    with tempfile.TemporaryDirectory(dir=state) as tmp:
        # Snapshot before verification. The CLI authenticates the signer and room context.
        packet = Path(tmp) / "packet"
        packet.write_bytes(bounded(args.packet, 256 * 1024))
        plain = Path(tmp) / "route"
        command = ["unseal", str(packet), str(plain), "--trust", str(args.trust),
                   "--context", f"mogra/route/v1/{args.room}"]
        for key in args.key:
            command.extend(["--key", str(key)])
        if args.passphrase_file:
            command.extend(["--passphrase-file", str(args.passphrase_file)])
        if args.factor_file:
            command.extend(["--factor-file", str(args.factor_file)])
        check(xsiar(command) == 0, "XSIAR could not unlock this room")
        return bounded(plain, LIMIT)


def launch(room, raw):
    os.umask(0o077)
    env = {"PATH": os.defpath, "HOME": str(Path.home()), "LC_ALL": "C"}
    if "XDG_STATE_HOME" in os.environ:
        env["XDG_STATE_HOME"] = os.environ["XDG_STATE_HOME"]
    if not raw.startswith(b"AUTO ") and "SSH_AUTH_SOCK" in os.environ:
        env["SSH_AUTH_SOCK"] = os.environ["SSH_AUTH_SOCK"]
    child = subprocess.Popen(
        [sys.executable, "-m", "mogra", "_worker", room], env=env, start_new_session=True,
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
    )
    try:
        child.stdin.write(raw)
        child.stdin.close()
        check(select.select([child.stdout], [], [], 50)[0], "Startup timed out")
        line = child.stdout.readline(300).decode().strip()
        check(line.startswith("Running at "), line or "Worker failed during startup")
        print(line)
    except BaseException:
        child.terminate()
        try:
            child.wait(15)
        except subprocess.TimeoutExpired:
            child.kill()
            child.wait()
        raise
    finally:
        child.stdout.close()


def diagnostic(exc):
    if isinstance(exc, TimeoutError):
        return "Operation timed out"
    if isinstance(exc, OSError):
        return f"Operating system error (errno {exc.errno})" if exc.errno else "Operating system error"
    return str(exc)


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if args[:1] == ["service"]:
        args = args[1:]
    if len(args) == 2 and args[0] == "_worker":
        os.umask(0o077)
        try:
            asyncio.run(serve(args[1], sys.stdin.buffer.read(LIMIT + 1)))
            return 0
        except (ValueError, TypeError, OSError, TimeoutError) as exc:
            if not sys.stdout.closed:
                print(diagnostic(exc) or "Worker startup timed out", flush=True)
            return 1
    p = argparse.ArgumentParser(prog="mogra", description="MOGRA privacy proxy and experimental private IP links")
    ops = p.add_subparsers(dest="op", required=True)
    for op in ("start", "status", "stop"):
        sub = ops.add_parser(op)
        sub.add_argument("--room", default="default")
        if op == "start":
            sub.add_argument("packet", type=Path, nargs="?")
            sub.add_argument("--listen-port", type=int)
            sub.add_argument("--trust", type=Path)
            sub.add_argument("--key", type=Path, action="append")
            sub.add_argument("--passphrase-file", type=Path)
            sub.add_argument("--factor-file", type=Path)
    browse = ops.add_parser("browser", help="Open an isolated, temporary Firefox session on Wayland")
    browse.add_argument("--room", default="default")
    app = ops.add_parser("app", help="Run a program in a loopback-only Linux namespace")
    app.add_argument("--room", default="default")
    app.add_argument("--wayland", action="store_true", help="Share the Wayland display with this program")
    app.add_argument("program", nargs=argparse.REMAINDER)
    pub = ops.add_parser("publish", help="Publish a local web server at a persistent native address")
    pub.add_argument("--room", default="default")
    pub.add_argument("--name", default="site")
    pub.add_argument("--origin-port", type=int, required=True)
    pub.add_argument("--site-port", type=int, default=80)
    ops.add_parser("check-profile").add_argument("json", type=Path)
    from . import client
    ops.add_parser("doctor", help="Check SOCKS on loopback without a site request").add_argument(
        "--listen-port", default=17650, type=int)
    client.arguments(ops.add_parser("connect", help="Connect via local routers or your own Linux room"))
    if sys.platform.startswith("linux") and args[:1] not in (["connect"], ["doctor"]):
        from . import iplink
        iplink.arguments(ops)
    parsed = p.parse_args(args)
    try:
        if parsed.op == "doctor":
            return client.doctor(parsed.listen_port)
        if parsed.op == "connect":
            return client.run(parsed)
        check(sys.platform.startswith("linux"), "Use mogra connect on this platform")
        if parsed.op == "network":
            iplink.run(parsed)
            return 0
        if parsed.op == "check-profile":
            parse(bounded(parsed.json, LIMIT))
            print("Profile format valid")
            return 0
        state = room_path(parsed.room)
        if parsed.op == "app":
            from . import browser

            return browser.launch_app(state, parsed.program, parsed.wayland)
        if parsed.op == "browser":
            from . import browser

            browser.launch(state)
        elif parsed.op == "publish":
            from .site import serve_site

            check(ROOM.fullmatch(parsed.name), "Invalid local site name")
            result = control(parsed.room, "sam")
            check(result.isdigit(), "Start a MOGRA room in automatic mode first")
            asyncio.run(serve_site(parsed.room, parsed.name, port(int(result)),
                                   port(parsed.origin_port), port(parsed.site_port)))
        elif parsed.op == "start":
            if parsed.packet:
                check(parsed.trust and parsed.key and parsed.listen_port is None,
                      "Profile mode requires --trust and --key, and uses the signed listening port")
                raw = unlock(parsed, state)
                parse(raw)
            else:
                check(not any((parsed.trust, parsed.key, parsed.passphrase_file, parsed.factor_file)),
                      "Use plain mogra start for automatic mode")
                selected = port(17650 if parsed.listen_port is None else parsed.listen_port)
                raw = f"AUTO {selected}".encode()
            launch(parsed.room, raw)
        else:
            try:
                response = control(parsed.room, parsed.op)
            except (ConnectionRefusedError, FileNotFoundError):
                print("Stopped")
                return int(parsed.op == "status")
            check(response == "Stopped" or response.startswith("Running at "), "Control request failed")
            print(response)
        return 0
    except KeyboardInterrupt:
        return 130
    except (OSError, ValueError, TypeError, ImportError, EOFError, ExceptionGroup) as exc:
        print(diagnostic(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
