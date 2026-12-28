"""Fail closed on prereleases, inconsistent metadata or unverified revisions."""
from pathlib import Path
import re
import sys
import tomllib
import xml.etree.ElementTree as ET


def main(version, revision, tested):
    root = Path(__file__).resolve().parents[1]
    stable = r"(?:0|[1-9][0-9]*)"
    if not re.fullmatch(rf"{stable}\.{stable}\.{stable}", version):
        raise SystemExit("Only stable major.minor.patch versions may be released")
    manifest = ET.parse(root / "android/AndroidManifest.xml").getroot()
    ns = "{http://schemas.android.com/apk/res/android}"
    service = tomllib.loads((root / "pyproject.toml").read_text())["project"]["version"]
    if version != service or version != manifest.get(ns + "versionName"):
        raise SystemExit("Android, Python and requested version must agree")
    if manifest.get("package") != "net.xsiar.mogra" or int(manifest.get(ns + "versionCode")) < 2:
        raise SystemExit("Unexpected app identity or version code")
    app = manifest.find("application")
    if any(app.get(ns + attr) != "false" for attr in ("debuggable", "allowBackup")):
        raise SystemExit("Unexpected application flags")
    if not re.fullmatch("[0-9a-f]{40}", revision) or tested != revision:
        raise SystemExit("Physical device approval missing or stale for this commit")


if __name__ == "__main__":
    main(*sys.argv[1:])
