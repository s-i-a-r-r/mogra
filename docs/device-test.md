# Pocket on a physical Android phone

[Release checklist](production.md) · [Route settings](android.md) · [Emulator evidence](testing.md#android-checks)

**Pocket 0.3.0 · build 2 · [86b7b61](https://github.com/s-i-a-r-r/mogra/commit/86b7b617f5ece141a4f6e853c57ee0f3fc145ab0)**

The maintainer reported that all nine cases passed on a physical ARM64 phone for this revision. The results below record that report. No independent reviewer examined the phone or network captures. The [production workflow](https://github.com/s-i-a-r-r/mogra/actions/runs/52421702286) verified the build and signature separately.

For a new revision, start a fresh worksheet on a dedicated ARM64 Android 10+ phone. Reset all outcomes to **untested** until measured.

## Before you start

1. Use only your own test phone, gateway, private routers and sites. Remove personal accounts and use a disposable app profile. Keep the test network isolated from public relays and unrelated users. Use synthetic hostnames, a lab CA trusted only on test clients and unique markers per case.
2. Capture traffic on the controlled gateway and keep local origin, DNS and upstream logs. Start before launching the app and continue through shutdown. Confirm the capture sees a direct control request with Pocket off. If you cannot observe either IP family, mark that case **untested**.
3. Use a clean checkout of the intended main commit. Follow [build prerequisites](android.md#build-and-inspect) on Linux. Connect just the dedicated phone with USB debugging authorized. Run from the repository root.

```sh
git status --porcelain
git rev-parse HEAD
adb get-state
adb shell getprop ro.product.cpu.abilist
adb shell getprop ro.build.version.release
bash android/build.sh
sha256sum android/build/emulator.apk
adb install android/build/emulator.apk
```

Stop if the tree is dirty, the phone lacks `arm64-v8a` or any command fails. Despite its filename, the disposable test APK includes both 64-bit architectures. It uses the same app ID as production and a different signing key. Do not replace a personal installation. Removing an old test install erases its local data. Never distribute this APK or install the synthetic probe on a personal phone.

## Record the run locally

Copy this table to a private record. Do not commit test captures, device IDs, IPs, credentials or production signing material.

| Field | Record |
| --- | --- |
| Revision and build | Full 40-character commit, test APK SHA-256, Android version, ABI |
| Environment | Date and time zone, route, selected scope, provider, excluded package, DNS settings |
| Observation | Case ID, fresh marker, expected path, actual path, local evidence reference |
| Decision | Pass, fail or untested, reason and reviewer |

## Routing and recovery

Run each applicable case from a clean session. Give each request an uncached marker. Compare both the destination log and the gateway trace. Seeing a page by itself tells you little about its route.

| ID | Action | Pass condition | Maintainer report · 0.3.0 |
| --- | --- | --- | --- |
| A | With Pocket off, fetch a controlled HTTPS page. Start Pocket, deny VPN permission, then retry with consent. | Direct control is visible. Denial shows no active VPN. With consent the selected request arrives through the configured upstream. | Pass |
| B | Select Browser. Use a real browser, a redirect, a third-party test image on a second owned host and an external handler. | Browser requests follow the expected route. The handler is measured separately as outside scope. | Pass |
| C | Select One app. Use different markers in the selected app and a second package. Repeat with a cached name. | Selected traffic goes through the upstream or fails. The control app remains outside scope. No direct fallback for the selected app. | Pass |
| D | Select System-wide. Exclude the actual Tor or SSH provider. Exercise two ordinary apps, IPv4, IPv6, DNS, UDP and QUIC. | No routing loop or unexplained direct traffic. Unsupported flows fail. Separate the provider’s own connections from the app requests. | Pass |
| E | Test local Tor and both forwarded room modes against lab HTTPS, v3 onion and native services. Repeat HTTPS with the wrong certificate hostname. | Allowed routes match the [mode table](android.md#1--choose-a-route). The client refuses the bad certificate. Disallowed destinations fail. | Pass |
| F | Set Manual SOCKS5 and proxy DNS. Try a wrong password, restart and try the old password. | Only the new session credentials work. Check for independent app DNS or direct connections outside the proxy. | Pass |
| G | Interrupt Tor, then SSH in a separate run. Change Wi-Fi networks in the lab, lock and resume. Repeat start and stop. | New requests during loss fail without bypass while covered. After reconnection verify a fresh request. Record dropped streams. | Pass |
| H | Revoke VPN consent, stop the service, then repeat with process termination. Keep the capture running. | No stale active indication. Record exactly when normal routes resume. Direct traffic after VPN loss is a documented risk. | Pass |
| I | Check recent apps, local logs, backup settings and crash handling using synthetic data. | No unexpected stored session password, marker, identity, hostname or path. | Pass |

**Example observation** · Case C, marker `pocket-c-01`. The room received the marker but the gateway also saw a direct DNS lookup from the selected app. Record **fail** and investigate before signing. This is an example only.

## Decision

- **Fail or untested** → retain the evidence privately, resolve the gap and repeat. Leave device approval unset for that revision.
- **Pass** → review all observations, confirm the tested SHA is still the intended main commit and follow [the release procedure](production.md#signing-and-publishing). Only the maintainer records the tested revision. A new commit needs fresh review.
- Remove test credentials and disable USB debugging when finished. Keep the P12 and its password off the test phone.
