"""Create a MOGRA keystore locally and provision only the protected environment."""
import argparse
import base64
import getpass
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import warnings

REPO = "github.com/s-i-a-r-r/mogra"
ENV = "android-production"
ALIAS = "mogra-pocket"
PIN = "ANDROID_CERT_SHA256"
OPTIONS = ["--repo", REPO, "--env", ENV]


def keytool(path, password, *args):
    return subprocess.run(
        ["keytool", *args, "-keystore", str(path), "-storetype", "PKCS12",
         "-alias", ALIAS, "-storepass:env", "POCKET_STORE_PASS"],
        env=dict(os.environ, POCKET_STORE_PASS=password), stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True).stdout


def fingerprint(path, password):
    return hashlib.sha256(keytool(path, password, "-exportcert")).hexdigest()


def create(directory, password):
    if len(password) < 20 or not password.isascii() or not password.isprintable() or password.strip() != password:
        raise SystemExit("Use at least 20 printable ASCII characters without surrounding spaces.")
    directory.mkdir(mode=0o700, parents=False, exist_ok=False)
    path = directory / "mogra-pocket.p12"
    keytool(path, password, "-genkeypair", "-keyalg", "RSA", "-keysize", "4096",
            "-validity", "14610", "-dname", "CN=MOGRA Pocket")
    path.chmod(0o600)
    print("Certificate SHA-256", fingerprint(path, password))
    print("Keep a separate encrypted backup of", path)


def github(kind, action, *args, data=None):
    return subprocess.run(
        ["gh", kind, action, *args, *OPTIONS], input=data if data is not None else b"",
        env={k: v for k, v in os.environ.items() if k not in ("GH_DEBUG", "DEBUG")},
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True).stdout


def provision(original, backup, password):
    if original.samefile(backup) or original.read_bytes() != backup.read_bytes():
        raise SystemExit("A separate, identical backup file is required.")
    data = backup.read_bytes()
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / "restore.p12"
        copy.write_bytes(data)
        digest = fingerprint(copy, password)
        keytool(copy, password, "-certreq")
    values = {"ANDROID_KEYSTORE_BASE64": base64.b64encode(data),
              "ANDROID_STORE_PASSWORD": password.encode(),
              "ANDROID_KEY_PASSWORD": password.encode(), "ANDROID_KEY_ALIAS": ALIAS.encode()}
    for kind, names in (("variable", {PIN}), ("secret", set(values))):
        existing = json.loads(github(kind, "list", "--json", "name"))
        if any(row["name"].upper() in names for row in existing):
            raise SystemExit("Existing signing settings or incomplete listing. Review before continuing.")
    print("Upload to", REPO, ENV, "with certificate SHA-256", digest)
    if input("Type the first 12 characters of the verified certificate digest to proceed: ") != digest[:12]:
        raise SystemExit("Cancelled before uploading.")
    for name, value in values.items():
        github("secret", "set", name, data=value)
    github("variable", "set", PIN, data=digest.encode())
    print("Signing settings stored. No release was started.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("create").add_argument("new_directory", type=Path)
    upload = sub.add_parser("provision")
    upload.add_argument("original", type=Path)
    upload.add_argument("backup", type=Path)
    args = parser.parse_args()
    if not sys.stdin.isatty():
        raise SystemExit("Run in a private interactive terminal.")
    warnings.simplefilter("error", getpass.GetPassWarning)
    os.umask(0o077)
    pw = getpass.getpass("Keystore password: ")
    if args.command == "create":
        if pw != getpass.getpass("Confirm password: "):
            raise SystemExit("Passwords differ.")
        create(args.new_directory, pw)
    else:
        provision(args.original, args.backup, pw)


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.CalledProcessError, getpass.GetPassWarning, ValueError):
        raise SystemExit("Setup stopped. Check files, JDK, gh login and environment settings. Review any partial upload.")
