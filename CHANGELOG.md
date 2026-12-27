# MOGRA changes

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
