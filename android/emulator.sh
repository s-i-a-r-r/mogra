#!/usr/bin/env bash
set -euo pipefail
export PATH="$ANDROID_HOME/cmdline-tools/latest/bin:$ANDROID_HOME/platform-tools:$PATH"
cd "$(dirname "$0")"
image='system-images;android-35;google_apis;x86_64'
sudo chown "$USER" /dev/kvm
sdkmanager 'emulator' "$image" >/dev/null
echo no | avdmanager create avd -f -n pocket -k "$image" -d pixel_6
adb start-server
"$ANDROID_HOME/emulator/emulator" -avd pocket -no-window -no-audio -no-boot-anim -no-snapshot -gpu swiftshader_indirect -no-metrics -cores 2 -memory 2048 >"$RUNNER_TEMP/boot.log" 2>&1 &
trap 'adb emu kill || true' EXIT
timeout 240 bash -c 'until adb shell getprop sys.boot_completed 2>/dev/null | grep -q 1; do sleep 2; done' || { tail -30 "$RUNNER_TEMP/boot.log"; exit 1; }
adb shell input keyevent 82
adb shell wm size 1080x2400
adb shell wm density 320
adb shell settings put global window_animation_scale 0
adb shell settings put global transition_animation_scale 0
adb shell settings put global animator_duration_scale 0
adb install build/*.apk
cp build/fixture.test "$RUNNER_TEMP/probe.apk"
adb install "$RUNNER_TEMP/probe.apk"
adb reverse tcp:17652 tcp:17652
adb forward tcp:17650 tcp:17650
adb shell settings put global private_dns_mode off
adb shell am start -W -n net.xsiar.mogra/.MainActivity
python3 test/device.py
