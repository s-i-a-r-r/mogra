#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
sdk=${ANDROID_HOME:?Set ANDROID_HOME to the Android SDK}
bt="$sdk/build-tools/35.0.0"
jar="$sdk/platforms/android-35/android.jar"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir -p "$work"/{gen,classes,dex,test} build
javac --release 8 -d "$work/test" src/Bridge.java test/BridgeTest.java
java -cp "$work/test" net.xsiar.mogra.BridgeTest
"$bt/aapt2" compile --dir res -o "$work/res.zip"
"$bt/aapt2" link -I "$jar" --manifest AndroidManifest.xml --java "$work/gen" -o "$work/app.apk" "$work/res.zip"
bash native.sh "$work"

javac -encoding UTF-8 --release 8 -classpath "$jar" -d "$work/classes" src/*.java "$work/gen/net/xsiar/mogra/R.java"
"$bt/d8" --min-api 29 --lib "$jar" --output "$work/dex" "$work"/classes/net/xsiar/mogra/*.class "$work"/classes/hev/htproxy/*.class
"$bt/dexdump" "$work/dex/classes.dex" >"$work/classes.txt"
grep -F "Class descriptor" "$work/classes.txt" | grep -F "Lhev/htproxy/TProxyService;"
zip -q -X -j "$work/app.apk" "$work/dex/classes.dex"
(cd "$work" && zip -q -X -r app.apk lib assets)
"$bt/zipalign" -f 4 "$work/app.apk" "$work/aligned.apk"
export PILOT_PASSWORD=$(openssl rand -hex 24)
keytool -genkeypair -keystore "$work/pilot.p12" -alias pilot -keyalg RSA -keysize 3072 -validity 3650 -dname "CN=MOGRA disposable pilot" -storepass:env PILOT_PASSWORD
out=build/MOGRA-Pocket-0.3.0a4-pilot1.apk
"$bt/apksigner" sign --ks "$work/pilot.p12" --ks-pass env:PILOT_PASSWORD --out "$out" "$work/aligned.apk"
"$bt/apksigner" verify --verbose --print-certs "$out"
"$bt/zipalign" -c 4 "$out"
(cd build && sha256sum "${out##*/}" | tee SHA256SUMS)
# A separate synthetic client, only for the disposable emulator. Never distribute it.
mkdir -p "$work/probe"
javac --release 8 -classpath "$jar" -d "$work/probe" test/probe/Probe.java
"$bt/aapt2" link -I "$jar" --manifest test/probe/AndroidManifest.xml -o "$work/test.apk"
"$bt/d8" --min-api 29 --lib "$jar" --output "$work/probe" "$work"/probe/net/xsiar/fixture/*.class
zip -q -X -j "$work/test.apk" "$work/probe/classes.dex"
"$bt/zipalign" -f 4 "$work/test.apk" "$work/test-aligned.apk"
"$bt/apksigner" sign --ks "$work/pilot.p12" --ks-pass env:PILOT_PASSWORD --out build/fixture.test "$work/test-aligned.apk"
