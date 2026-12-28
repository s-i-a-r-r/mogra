"""Run inside the isolated Linux start/stop lab with real Tor and i2pd."""
import asyncio
import os
from pathlib import Path
import socket
import subprocess
import secrets
import time

from mogra.daemon import room_path
from mogra.client import greeting


def own_tor(directory):
    matches = []
    for path in Path("/proc").glob("[0-9]*/cmdline"):
        try:
            if path.stat().st_uid != os.getuid():
                continue
            args = path.read_bytes().split(b"\0")
            if args[0].endswith(b"/tor") and os.fsencode(directory / "torrc") in args:
                matches.append(int(path.parent.name))
        except (FileNotFoundError, ProcessLookupError, PermissionError):
            continue
    assert len(matches) == 1, "Expected exactly one test Tor"
    return matches[0]


def test_recovery(room):
    root = room_path(room)
    directory, = (p.parent for p in root.glob("s*/torrc"))
    pid = own_tor(directory)
    os.kill(pid, 9)
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        asyncio.run(greeting(17659))
        try:
            if own_tor(directory) != pid:
                with socket.socket(socket.AF_UNIX) as client:
                    client.settimeout(2)
                    client.connect(str(directory / "tor"))
                    client.sendall(b"\x05\x01\x02")
                    if client.recv(2, socket.MSG_WAITALL) == b"\x05\x02":
                        print("Managed Tor replaced. Room and SOCKS negotiation available.")
                        return
        except (OSError, AssertionError):
            pass
        time.sleep(.15)
    raise AssertionError("Tor recovery deadline expired")


if __name__ == "__main__":
    assert {name for _, name in socket.if_nameindex()} == {"lo"}, "Requires isolated namespace"
    room = "ci-" + secrets.token_hex(6)
    subprocess.run(["mogra", "start", "--room", room, "--listen-port", "17659"], check=True)
    try:
        test_recovery(room)
    finally:
        subprocess.run(["mogra", "stop", "--room", room], check=True)
    assert not (room_path(room) / "control").exists()
