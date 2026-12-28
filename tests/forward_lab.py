"""Exercise the portable OpenSSH command through a disposable test relay."""
import getpass
import os
import socket
import socketserver
import subprocess
import threading
import time

from mogra.client import forward
from mogra.daemon import room_path


def verify_forward(room, node, directory):
    class Marker(socketserver.BaseRequestHandler):
        def handle(self):
            self.request.sendall(b"local-fixture")

    known = directory / "known"
    addr = node["address"]
    known.write_text(f"[{addr}]:{node['port']} {node['host_key']}\n")
    endpoint = room_path(room) / "browser"
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    command = forward(f"{getpass.getuser()}@{addr}", os.getuid(), room, port, node["port"],
                      str(directory / "client-0"))
    command[1:1] = ["-o", f"UserKnownHostsFile={known}", "-o", "BatchMode=yes"]
    with socketserver.UnixStreamServer(str(endpoint), Marker) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with subprocess.Popen(command) as child:
                try:
                    for _ in range(100):
                        if child.poll() is not None:
                            raise RuntimeError("Test SSH connection stopped early")
                        try:
                            remote = socket.create_connection(("127.0.0.1", port), timeout=5)
                        except ConnectionRefusedError:
                            time.sleep(.05)
                            continue
                        with remote, remote.makefile("rb") as data:
                            if data.read(13) != b"local-fixture":
                                raise RuntimeError("Unexpected forwarded data")
                        print("SSH loopback forward reached the private room socket.")
                        return
                    raise TimeoutError("SSH test forward did not start")
                finally:
                    child.terminate()
        finally:
            server.shutdown()
            thread.join()
            endpoint.unlink(missing_ok=True)
