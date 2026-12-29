# MOGRA changes

## 0.3.0 · MOGRA Pocket for Android

**[Download MOGRA Pocket 0.3.0](https://github.com/s-i-a-r-r/mogra/releases/download/v0.3.0/MOGRA-Pocket-0.3.0.apk)** · [SHA256SUMS](https://github.com/s-i-a-r-r/mogra/releases/download/v0.3.0/SHA256SUMS) · [Release verification](https://github.com/s-i-a-r-r/mogra/actions/runs/52421702286)

- Keep Python package publishing independent of the Android release.
- Require a verified production signer, commit-specific device review and matching CI results for [Android releases](docs/production.md).
- Remove the disposable APK upload from routine checks and pass VPN configuration directly to the native engine in memory.
- Test Android VPN scopes with certificate-checked HTTPS and exercise the installed Python wheel without publishing.
- Verify downloaded APKs offline against the public certificate, application ID, version and release checksum. [Instructions](docs/android.md#verify-a-release-download)
- Add a [physical phone worksheet](docs/device-test.md), a [Tor recovery diagram](docs/apps.md#when-tor-stops-intermittently) and links to the recorded package and emulator jobs.
- [MOGRA Pocket](docs/android.md) adds app, browser and system VPN scopes plus manual SOCKS. The APK needs an existing local Tor provider or forwarded room.
- A running Linux automatic room can replace an exited Tor process after 1, 3 and 9 seconds, up to three replacements per room lifetime. Existing streams can break. Explicit stop cancels recovery.
- [Test results](docs/testing.md) cover 42 Python methods. The Android emulator uses separate fixtures.

## 0.3.0a4 · Alpha

- Run a selected Linux program with `mogra app` in a temporary loopback-only namespace.
- Use `mogra connect` or `mogra-client` with existing local routers or a private Linux host over SSH.
- Check a local SOCKS listener with `mogra doctor` without sending a destination.
- Add client jobs for Linux, macOS and Windows. Document experimental Android CLI use.
- Exercise the forwarded room, isolated curl and portable Tor path in private labs. Wait for Chutney bootstrap before fetching a site.
- [Choose an app](docs/apps.md) · [Testing](docs/testing.md) · [Limitations](docs/testing.md#unverified-areas)

## 0.3.0a3 · Alpha

- Added [mogra browser](docs/browser.md) for isolated Firefox sessions on compatible Linux Wayland desktops.
- Added a per-room, owner-only browser socket for automatic rooms. Restart existing rooms after upgrading.
- Made the Debian and Ubuntu Firefox launcher’s `which` dependency available inside the session without mounting the full host configuration directory.
- Added browser preference tests and a disconnected Firefox integration fixture.

## 0.3.0a2 · Alpha

| Area | What changed |
| --- | --- |
| Startup | Worker, Tor, i2pd and pilot SSH now receive only selected environment values. Install dependencies in the interpreter running MOGRA. |
| Diagnostics | Router startup errors give the exit code. CLI OS errors omit the filename. |
| Publisher | The example origin serves a fixed page without access logs or a version banner. Replace the old example manually if already running. |
| Tests | Added 13 offline privacy tests. Removed public website requests from the integration suite and moved automatic startup into a loopback-only namespace. |
| Packaging | Pinned the build backend, included the manual, and added illustrated browser, route and key guides. |

The [offline review](docs/privacy-audit.md) records the original findings. This experimental update does not supply a public relay network or a device-wide traffic policy.
