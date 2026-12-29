"""Check an official Pocket download offline using the matching trusted source tag."""
import argparse
import hashlib
import os
from pathlib import Path
import re
import subprocess
import xml.etree.ElementTree as ET

# Public DER signing certificate digest. Never take the expected signer from a download.
CERT_SHA256 = "b4ca7f8a1b50239d262af1868b8e24830fc1b52a9b13762012a78c3b4ac909a9"
MANIFEST = ET.parse(Path(__file__).with_name("AndroidManifest.xml")).getroot()
ANDROID = "{http://schemas.android.com/apk/res/android}"
VERSION = MANIFEST.attrib[ANDROID + "versionName"]
CODE = MANIFEST.attrib[ANDROID + "versionCode"]
FILENAME = f"MOGRA-Pocket-{VERSION}.apk"


def sdk_output(tool, *args):
    home = os.environ.get("ANDROID_HOME")
    if not home or not Path(home).is_absolute():
        raise ValueError("Set ANDROID_HOME to the absolute path of your Android SDK")
    exe = Path(home) / "build-tools" / "35.0.0" / tool
    return subprocess.run([str(exe), *args], capture_output=True, check=True,
                          text=True, timeout=90).stdout


def verify(directory):
    apk = directory.resolve() / FILENAME
    sums = apk.with_name("SHA256SUMS")
    if any(p.is_symlink() or not p.is_file() for p in (apk, sums)):
        raise ValueError(f"Expected regular files {FILENAME} and SHA256SUMS")
    with sums.open("rb") as stream:
        record = stream.read(512)
    with apk.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if record != f"{digest}  {FILENAME}\n".encode("ascii"):
        raise ValueError("Checksum or release filename mismatch")

    report = sdk_output("apksigner", "verify", "--verbose", "--print-certs", str(apk))
    counts = re.findall(r"^Number of signers: (.*)$", report, re.M)
    signers = re.findall(r"^Signer #([0-9]+) certificate SHA-256 digest: (.*)$", report, re.M)
    if counts != ["1"] or signers != [("1", CERT_SHA256)]:
        raise ValueError("Expected one signer matching the MOGRA production certificate")

    info = sdk_output("aapt", "dump", "badging", str(apk))
    package = (f"package: name='net.xsiar.mogra' versionCode='{CODE}' "
               f"versionName='{VERSION}'")
    if not info.startswith(package):
        raise ValueError("Unexpected application ID, version code or version name")
    return digest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help=f"Folder with {FILENAME} and SHA256SUMS")
    try:
        sha = verify(parser.parse_args().directory)
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        raise SystemExit(f"Do not install. Verification failed: {exc}") from None
    print(f"PASS {FILENAME} (build {CODE}) — checksum, signature, signer and package match")
    print("APK SHA-256", sha)
