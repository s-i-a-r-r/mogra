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
