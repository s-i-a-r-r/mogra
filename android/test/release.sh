#!/usr/bin/env bash
# Runs with an ephemeral test key. A production signing environment is never
# referenced from PRs, and test outputs stay on this runner.
set -euo pipefail
cd "$(dirname "$0")/.."
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
bt="$ANDROID_HOME/build-tools/35.0.0"
export ANDROID_STORE_PASSWORD=$(openssl rand -hex 24)
export ANDROID_KEY_PASSWORD="$ANDROID_STORE_PASSWORD"
export ANDROID_KEY_ALIAS=fixture
keytool -genkeypair -keystore "$work/fixture.p12" -alias fixture -keyalg RSA -keysize 3072 -validity 2 -dname "CN=CI fixture" -storepass:env ANDROID_STORE_PASSWORD
export ANDROID_KEYSTORE_BASE64=$(base64 -w0 "$work/fixture.p12")
export ANDROID_CERT_SHA256=$(keytool -exportcert -alias fixture -keystore "$work/fixture.p12" -storepass:env ANDROID_STORE_PASSWORD | sha256sum | cut -d' ' -f1)
if ANDROID_CERT_SHA256=$(printf '%064d' 0) bash sign.sh build/aligned.bin "$work/rejected.apk"; then
  echo "Wrong signing identity accepted"; exit 1
fi
test ! -e "$work/rejected.apk"
if ANDROID_KEYSTORE_BASE64="" bash sign.sh build/aligned.bin "$work/missing.apk"; then
  echo "Missing keystore accepted"; exit 1
fi
test ! -e "$work/missing.apk"
bash sign.sh build/aligned.bin "$work/signed.apk"
"$bt/apksigner" verify "$work/signed.apk"
echo "PASS signing key required, signer mismatch refused, expected signer verified"

# Test the download path with a real disposable APK. Only the test process
# substitutes the fixture pin. The normal CLI must refuse this same file.
python3 test/download.py -v
python3 - "$work" <<'PY'
import hashlib
import os
from pathlib import Path
import sys
from unittest.mock import patch
import verify_release as release

root = Path(sys.argv[1])
apk = root / release.FILENAME
(root / "signed.apk").rename(apk)
with apk.open("rb") as stream:
    digest = hashlib.file_digest(stream, "sha256").hexdigest()
(root / "SHA256SUMS").write_text(f"{digest}  {apk.name}\n")
with patch.object(release, "CERT_SHA256", os.environ["ANDROID_CERT_SHA256"]):
    if release.verify(root) != digest:
        raise SystemExit("Fixture verification failed")
PY
if python3 verify_release.py "$work" > "$work/refusal" 2>&1; then
  echo "Production verifier accepted a test signer"; exit 1
fi
grep -F 'Expected one signer matching the MOGRA production certificate' "$work/refusal"
echo "PASS download verified with fixture pin, refused by production verifier"
