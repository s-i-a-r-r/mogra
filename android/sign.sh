#!/usr/bin/env bash
# Only called with the protected signing environment or disposable test inputs.
set -euo pipefail
umask 077
: "${ANDROID_KEYSTORE_BASE64:?Missing keystore}" "${ANDROID_STORE_PASSWORD:?Missing store password}"
: "${ANDROID_KEY_PASSWORD:?Missing key password}" "${ANDROID_KEY_ALIAS:?Missing alias}"
: "${ANDROID_CERT_SHA256:?Missing certificate fingerprint}"
[[ "$ANDROID_CERT_SHA256" =~ ^[A-Fa-f0-9]{64}$ && -s "$1" && ! -e "$2" ]] || exit 1
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
printf %s "$ANDROID_KEYSTORE_BASE64" | base64 --decode > "$work/key"
unset ANDROID_KEYSTORE_BASE64
bt="$ANDROID_HOME/build-tools/35.0.0"
cert=$(keytool -exportcert -keystore "$work/key" -alias "$ANDROID_KEY_ALIAS" -storepass:env ANDROID_STORE_PASSWORD | sha256sum | cut -d' ' -f1)
[[ "$cert" == "${ANDROID_CERT_SHA256,,}" ]] || { echo "Signing identity mismatch"; exit 1; }
"$bt/zipalign" -c 4 "$1"
"$bt/apksigner" sign --ks "$work/key" --ks-key-alias "$ANDROID_KEY_ALIAS" \
  --ks-pass env:ANDROID_STORE_PASSWORD --key-pass env:ANDROID_KEY_PASSWORD \
  --out "$work/signed.apk" "$1"
unset ANDROID_STORE_PASSWORD ANDROID_KEY_PASSWORD
"$bt/apksigner" verify --verbose --print-certs "$work/signed.apk" > "$work/report"
grep -Fx "Signer #1 certificate SHA-256 digest: $cert" "$work/report"
grep -Fx 'Number of signers: 1' "$work/report"
"$bt/zipalign" -c 4 "$work/signed.apk"
mv "$work/signed.apk" "$2"
