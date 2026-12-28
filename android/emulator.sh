#!/usr/bin/env bash
set -euo pipefail
export PATH="$ANDROID_HOME/cmdline-tools/latest/bin:$ANDROID_HOME/platform-tools:$PATH"
cd "$(dirname "$0")"
image='system-images;android-35;google_apis;x86_64'
sudo chown "$USER" /dev/kvm
sdkmanager 'emulator' "$image" >/dev/null
export ANDROID_USER_HOME="$HOME/.android"
export ANDROID_AVD_HOME="$ANDROID_USER_HOME/avd"
mkdir -p "$ANDROID_AVD_HOME"
echo no | avdmanager create avd -f -n pocket -k "$image" -p "$ANDROID_AVD_HOME/pocket.avd"
test -s "$ANDROID_AVD_HOME/pocket.avd/config.ini"
printf 'avd.ini.encoding=UTF-8\npath=%s/pocket.avd\ntarget=android-35\n' "$ANDROID_AVD_HOME" > "$ANDROID_AVD_HOME/pocket.ini"
"$ANDROID_HOME/emulator/emulator" -list-avds | grep -x pocket
adb start-server
"$ANDROID_HOME/emulator/emulator" -avd pocket -no-window -no-audio -no-boot-anim -no-snapshot -gpu swiftshader_indirect -no-metrics -cores 2 -memory 2048 >"$RUNNER_TEMP/boot.log" 2>&1 &
export EMU_PID=$!
trap 'adb emu kill || true' EXIT
timeout 240 bash -c 'until adb shell getprop sys.boot_completed 2>/dev/null | grep -q 1; do kill -0 "$EMU_PID" || exit 1; sleep 2; done' || { tail -30 "$RUNNER_TEMP/boot.log"; exit 1; }
adb shell svc power stayon true
adb shell input keyevent KEYCODE_WAKEUP
adb shell wm dismiss-keyguard
adb shell input keyevent 82
adb shell wm size 1080x2400
adb shell wm density 320
adb shell settings put global window_animation_scale 0
adb shell settings put global transition_animation_scale 0
adb shell settings put global animator_duration_scale 0
adb install build/emulator.apk
cp build/fixture.test "$RUNNER_TEMP/probe.apk"
adb install "$RUNNER_TEMP/probe.apk"
adb reverse tcp:17652 tcp:17652
adb forward tcp:17650 tcp:17650
adb shell settings put global private_dns_mode off
adb shell wm dismiss-keyguard
python3 -u test/device.py || {
  adb logcat -d -s Vpn:E VpnManagerService:E linker:E | tail -15 || true
  adb logcat -b crash -d -t 60 | grep -E 'FATAL EXCEPTION|net.xsiar.mogra|Caused by|AndroidRuntime: java' || true
  exit 1
}
