"""Launch Tor and i2pd without changing system services or network settings."""

import asyncio
import contextlib
import os
import shutil
import signal
import socket
from pathlib import Path

from . import sam
from .profile import check
from .site import safe_dir, state_root


def executable(name):
    binary = shutil.which(name, path="/usr/sbin:/usr/bin:/sbin:/bin:/usr/local/bin")
    check(binary, "Install the tor and i2pd Linux packages before starting MOGRA")
    return binary


def port_number():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


async def stop_process(process):
    if process.returncode is not None:
        return
    with contextlib.suppress(ProcessLookupError):
        os.killpg(process.pid, signal.SIGTERM)
    try:
        await asyncio.wait_for(process.wait(), 5)
    except TimeoutError:
        with contextlib.suppress(ProcessLookupError):
            os.killpg(process.pid, signal.SIGKILL)
        await process.wait()


class ManagedTor:
    """Keep the room bound across transient Tor exits, with a finite restart budget."""

    def __init__(self, child, spawn, stopping, delays=(1, 3, 9)):
        self.child = child
        self.spawn = spawn
        self.stopping = stopping
        self.delays = delays
        self.pending = None

    @property
    def returncode(self):
        return self.child.returncode

    async def wait(self):
        for delay in self.delays:
            await self.child.wait()
            try:
                await asyncio.wait_for(self.stopping.wait(), delay)
            except TimeoutError:
                pass
            if self.stopping.is_set():
                return self.returncode
            # A concurrent stop must still collect a newly created child.
            self.pending = asyncio.create_task(self.spawn())
            try:
                self.child = await asyncio.shield(self.pending)
            except OSError:
                self.pending = None
                return self.returncode
            self.pending = None
        return await self.child.wait()

    async def close(self):
        if self.pending:
            with contextlib.suppress(OSError):
                self.child = await self.pending
        await stop_process(self.child)


@contextlib.asynccontextmanager
async def routers(room, directory, stopping):
    tor, i2pd = executable("tor"), executable("i2pd")
    certs = next((p for p in (Path("/usr/share/i2pd/certificates"),
                              Path("/var/lib/i2pd/certificates"), Path("/etc/i2pd/certificates"))
                  if (p / "reseed").is_dir()), None)
    check(certs, "Install the i2pd reseed certificates from your distribution")
    folder = state_root() / room
    # Distribution AppArmor profiles normally grant access to the user's .i2pd tree.
    i2p_root = Path.home() / ".i2pd"
    i2p_root.mkdir(mode=0o700, exist_ok=True)
    i2p_dir = i2p_root / ("mogra-" + room)
    for path in (folder, folder / "tor", i2p_dir, i2p_dir / "empty"):
        path.mkdir(mode=0o700, exist_ok=True)
        safe_dir(path)
    sam_port = port_number()
    # Use a native config file. Older i2pd releases parse boolean CLI switches differently.
    config = i2p_dir / "managed.conf"
    config_options = [
        f"tunconf={i2p_dir}/empty/tunnels.conf", f"tunnelsdir={i2p_dir}/empty",
        f"certsdir={certs}", "reseed.verify=true", "daemon=false", "service=false",
        "notransit=true", "loglevel=none", "http.enabled=false", "httpproxy.enabled=false",
        "socksproxy.enabled=false", "i2pcontrol.enabled=false", "bob.enabled=false",
        "i2cp.enabled=false", "upnp.enabled=false", "sam.enabled=true", "sam.address=127.0.0.1",
        f"sam.port={sam_port}", "sam.portudp=0",
    ]
    check(all("\n" not in v and "\r" not in v for v in config_options), "Unsupported state path")
    config.write_text("\n".join(config_options) + "\n")
    torrc = directory / "torrc"
    torrc.touch(mode=0o600)
    commands = (
        [tor, "-f", str(torrc), "--DataDirectory", str(folder / "tor"),
         "--SocksPort", f"unix:{directory}/tor IsolateSOCKSAuth", "--ClientOnly", "1",
         "--AvoidDiskWrites", "1", "--Log", "err stderr"],
        [i2pd, f"--datadir={i2p_dir}", f"--conf={config}"],
    )
    async with contextlib.AsyncExitStack() as stack:
        children = []
        async def launch(cmd):
            return await asyncio.create_subprocess_exec(
                *cmd, stdin=asyncio.subprocess.DEVNULL, stdout=asyncio.subprocess.DEVNULL,
                stderr=asyncio.subprocess.DEVNULL, start_new_session=True,
                env={"PATH": os.defpath, "HOME": str(Path.home()), "LC_ALL": "C"})

        async def restart_tor():
            # Only this room's reaped process owned the old socket.
            (directory / "tor").unlink(missing_ok=True)
            return await launch(commands[0])

        tor_process = ManagedTor(await launch(commands[0]), restart_tor, stopping)
        stack.push_async_callback(tor_process.close)
        i2p_process = await launch(commands[1])
        stack.push_async_callback(stop_process, i2p_process)
        children.extend([tor_process, i2p_process])
        async with asyncio.timeout(35):
            while True:
                check(not stopping.is_set(), "Startup interrupted")
                for child, cmd in zip(children, commands, strict=True):
                    if child.returncode is not None:
                        raise ValueError(f"{Path(cmd[0]).name} startup failed (exit {child.returncode})")
                if (directory / "tor").is_socket():
                    try:
                        async with sam.connection(sam_port):
                            break
                    except ConnectionRefusedError:
                        pass
                await asyncio.sleep(.1)
        yield children, sam_port
