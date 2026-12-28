"""Standalone stdlib helper mounted inside the disposable browser namespace."""

import asyncio
import json
import os
from pathlib import Path
import resource
import socket
import sys


def check_network():
    if {name for _, name in socket.if_nameindex()} != {"lo"}:
        raise RuntimeError("Expected loopback only")


def profile(folder, port):
    prefs = {
        "network.proxy.type": 1, "network.proxy.socks": "127.0.0.1",
        "network.proxy.socks_port": port, "network.proxy.socks_version": 5,
        "network.proxy.socks_remote_dns": True, "network.proxy.socks5_remote_dns": True,
        "network.proxy.no_proxies_on": "", "network.proxy.failover_direct": False,
        "network.trr.mode": 5, "network.dns.disablePrefetch": True,
        "network.dns.disablePrefetchFromHTTPS": True, "network.prefetch-next": False,
        "network.predictor.enabled": False, "network.http.speculative-parallel-limit": 0,
        "network.http.http3.enable": False, "media.peerconnection.enabled": False,
        "privacy.resistFingerprinting": True, "privacy.resistFingerprinting.letterboxing": True,
        "webgl.disabled": True, "geo.enabled": False, "dom.battery.enabled": False,
        "privacy.firstparty.isolate": True, "network.cookie.cookieBehavior": 1,
        "browser.privatebrowsing.autostart": True, "signon.rememberSignons": False,
        "browser.shell.checkDefaultBrowser": False, "browser.startup.page": 0,
        "browser.startup.homepage": "about:blank", "browser.newtabpage.enabled": False,
        "browser.urlbar.suggest.searches": False, "browser.search.suggest.enabled": False,
        "network.captive-portal-service.enabled": False, "network.connectivity-service.enabled": False,
        "datareporting.healthreport.uploadEnabled": False, "toolkit.telemetry.enabled": False,
    }
    (folder / "user.js").write_text("".join(
        f'user_pref("{name}", {json.dumps(value)});\n' for name, value in prefs.items()))


async def pump(reader, writer):
    while data := await reader.read(65536):
        writer.write(data)
        await writer.drain()
    writer.write_eof()


async def forward(client, reply):
    upstream = None
    try:
        peer, upstream = await asyncio.open_unix_connection("/gateway.sock")
        async with asyncio.TaskGroup() as tasks:
            tasks.create_task(pump(client, upstream))
            tasks.create_task(pump(peer, reply))
    except (OSError, ExceptionGroup):
        pass
    finally:
        if upstream:
            upstream.close()
        reply.close()


def application_env(port):
    env = {k: v for k, v in os.environ.items() if not k.lower().endswith("_proxy")}
    env["ALL_PROXY"] = env["all_proxy"] = f"socks5h://127.0.0.1:{port}"
    return env


async def main(firefox, *options):
    check_network()
    os.umask(0o077)
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    folder = Path.home() / "profile"
    folder.mkdir(mode=0o700)
    # Every application has a separate loopback interface. A known port lets
    # applications with their own proxy dialog use the same isolated listener.
    bind_port = 17650 if firefox == "--app" else 0
    async with await asyncio.start_server(forward, "127.0.0.1", bind_port) as gateway:
        port = gateway.sockets[0].getsockname()[1]
        if firefox == "--app":
            app = await asyncio.create_subprocess_exec(*options, env=application_env(port))
            code = await app.wait()
            return code if code >= 0 else 128 - code
        profile(folder, port)
        process = await asyncio.create_subprocess_exec(
            firefox, "-no-remote", "-profile", str(folder), *(options or ["about:blank"]))
        return await process.wait()


if __name__ == "__main__":
    sys.exit(asyncio.run(main(*sys.argv[1:])))
