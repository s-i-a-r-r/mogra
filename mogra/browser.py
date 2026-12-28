"""Start a disposable Firefox session in a Linux network namespace."""

import os
from pathlib import Path
import re
import stat
import subprocess

from .profile import check


def display():
    name = os.getenv("WAYLAND_DISPLAY", "")
    check(re.fullmatch(r"wayland-[0-9]+", name), "A native Wayland session is required")
    runtime = Path(os.getenv("XDG_RUNTIME_DIR", ""))
    check(runtime.is_absolute() and runtime.stat().st_uid == os.getuid()
          and not runtime.stat().st_mode & 0o077, "Expected a private Wayland runtime directory")
    path = runtime / name
    check(stat.S_ISSOCK(path.lstat().st_mode) and path.stat().st_uid == os.getuid(),
          "Wayland display unavailable")
    return path


def command(endpoint, firefox, screen):
    # Bind the socket inode, never the room directory. Restarting a room cannot
    # silently attach an old browser to its replacement.
    cmd = [
        "/usr/bin/bwrap", "--unshare-user", "--unshare-pid", "--unshare-ipc",
        "--unshare-uts", "--hostname", "browser", "--unshare-net",
        "--new-session", "--die-with-parent", "--cap-drop", "ALL", "--clearenv",
        "--setenv", "PATH", "/usr/bin:/bin", "--setenv", "HOME", "/tmp/visitor",
        "--setenv", "LANG", "C.UTF-8", "--setenv", "XDG_RUNTIME_DIR", "/tmp/runtime",
        "--setenv", "MOZ_CRASHREPORTER_DISABLE", "1", "--setenv", "NO_AT_BRIDGE", "1",
        "--ro-bind", "/usr", "/usr", "--proc", "/proc", "--dev", "/dev",
        "--tmpfs", "/tmp", "--perms", "0700", "--dir", "/tmp/visitor",
        "--perms", "0700", "--dir", "/tmp/runtime", "--chdir", "/tmp/visitor",
        "--ro-bind", str(endpoint), "/gateway.sock",
        "--ro-bind", str(Path(__file__).with_name("_isolated.py").absolute()), "/session.py",
    ]
    for dest in ("/bin", "/sbin", "/lib", "/lib64", "/etc/ld.so.cache", "/etc/fonts",
                 # Debian's /usr/bin/which points here. Firefox wrappers use it.
                 "/etc/alternatives/which", "/etc/ssl/certs"):
        if Path(dest).is_symlink():
            cmd.extend(["--symlink", os.readlink(dest), dest])
        elif Path(dest).exists():
            cmd.extend(["--ro-bind", dest, dest])
    if screen is not None:
        cmd.extend(["--ro-bind", str(screen), "/tmp/runtime/wayland-0",
                    "--setenv", "WAYLAND_DISPLAY", "wayland-0",
                    "--setenv", "MOZ_ENABLE_WAYLAND", "1"])
    cmd.extend(["--", "/usr/bin/python3", "-I", "-S", "/session.py", firefox])
    return cmd


def endpoint_for(room):
    endpoint = room / "browser"
    check(endpoint.is_socket() and not endpoint.is_symlink()
          and endpoint.stat().st_uid == os.getuid() and not endpoint.stat().st_mode & 0o077,
          "Start or restart this room in automatic mode with the updated MOGRA")
    check(os.geteuid() != 0, "Run as an unprivileged user")
    check(Path("/usr/bin/bwrap").is_file(), "Install bubblewrap for isolated sessions")
    return endpoint


def app_command(endpoint, args, screen):
    check(args and args[0], "Specify an installed program after --")
    binary = Path(args[0])
    if not binary.is_absolute():
        check("/" not in args[0], "Use a command name or absolute path under /usr")
        binary = Path("/usr/bin") / binary
    binary = binary.resolve()
    check(binary.is_relative_to("/usr") and binary.is_file() and os.access(binary, os.X_OK),
          "Expected an executable installed under /usr")
    return [*command(endpoint, "--app", screen), str(binary), *args[1:]]


def launch_app(room, args, wayland=False):
    endpoint = endpoint_for(room)
    if args[:1] == ["--"]:
        args = args[1:]
    cmd = app_command(endpoint, args, display() if wayland else None)
    result = subprocess.run(cmd, stdin=subprocess.DEVNULL, env={"PATH": os.defpath})
    return result.returncode if result.returncode >= 0 else 128 - result.returncode


def launch(room):
    endpoint = endpoint_for(room)
    firefox = next((p for p in (Path("/usr/bin/firefox-esr"), Path("/usr/bin/firefox"))
                    if p.is_file() and p.resolve().is_relative_to("/usr")), None)
    check(firefox, "Install a native Firefox or Firefox ESR package under /usr")
    cmd = command(endpoint, str(firefox), display())
    result = subprocess.run(cmd, stdin=subprocess.DEVNULL, env={"PATH": os.defpath},
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    check(result.returncode == 0,
          "Isolated browser failed. Check bubblewrap, user namespaces, native Firefox and Wayland. No fallback.")
