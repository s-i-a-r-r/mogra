"""Validate the unsigned Pocket package allowlist without extracting files."""
import sys
from zipfile import BadZipFile, ZipFile

REQUIRED = {"AndroidManifest.xml", "classes.dex", "resources.arsc",
            "lib/arm64-v8a/libhev-socks5-tunnel.so", "lib/x86_64/libhev-socks5-tunnel.so"}


def verify(path):
    with ZipFile(path) as apk:
        names = set()
        for item in apk.infolist():
            name = item.filename
            if (name in names or "\\" in name or item.orig_filename != name or
                    any(part in {"", ".", ".."} for part in name.removesuffix("/").split("/"))):
                raise ValueError("Duplicate or invalid package path")
            names.add(name)
            if item.is_dir():
                continue
            if name in REQUIRED:
                if not item.file_size:
                    raise ValueError("Empty package component")
            elif not ((name.startswith("assets/licenses/") and name.endswith(".txt"))
                      or (name.startswith("res/") and name.endswith(".xml"))):
                raise ValueError("Unexpected file in unsigned package")
        if not REQUIRED <= names or apk.testzip() is not None:
            raise ValueError("Missing or corrupt package component")


if __name__ == "__main__":
    try:
        verify(sys.argv[1])
    except (BadZipFile, ValueError, OSError) as exc:
        raise SystemExit(f"Package refused: {exc}")
    print("PASS: unsigned package inventory, ZIP integrity, ARM64 and x86-64")
