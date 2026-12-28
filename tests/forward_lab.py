"""Exercise the portable OpenSSH command against a live disposable test room."""
import getpass
import socket
import subprocess
import time

from mogra.client import forward


def verify_forward(listen, node, directory, onion):
    known = directory / "known"
    addr = node["address"]
    known.write_text(f"[{addr}]:{node['port']} {node['host_key']}\n")
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    command = forward(f"{getpass.getuser()}@{addr}", listen, port, node["port"],
                      str(directory / "client-0"))
    command[1:1] = ["-o", f"UserKnownHostsFile={known}", "-o", "BatchMode=yes"]
    with subprocess.Popen(command) as child:
        try:
            for _ in range(100):
                if child.poll() is not None:
                    raise RuntimeError("Test SSH connection stopped early")
                result = subprocess.run(
                    ["curl", "--noproxy", "", "--proxy", f"socks5h://127.0.0.1:{port}",
                     "-fsS", "--max-time", "6", f"http://{onion}/"],
                    capture_output=True, timeout=8)
                if result.returncode == 7:
                    time.sleep(.05)
                    continue
                if result.returncode or result.stdout != b"tor-ok!":
                    raise RuntimeError("Unexpected forwarded response")
                print("OpenSSH forward reached the test room and returned the expected marker.")
                return
            raise TimeoutError("SSH test forward did not start")
        finally:
            child.terminate()
