# Isolated Firefox sessions

![Only the room gateway crosses the browser network boundary](assets/browser.svg)

## Start on a compatible Linux desktop

Use a native Firefox or Firefox ESR package, a Wayland desktop, Bubblewrap with user and network namespace support, and system Python 3.11+. The example assumes Debian 13 with the MOGRA virtual environment activated. Restart an existing room after upgrading so it creates the new socket.

```sh
sudo apt-get install bubblewrap firefox-esr
mogra start
mogra browser
```

Run MOGRA as your ordinary desktop user. The launcher opens a blank window. Close it to discard the session. Run `mogra stop` when done with the room. **Save nothing important inside this window.** Its temporary profile and downloads disappear with the sandbox. A crash or system swap may still leave traces.

| Goal | Command |
| --- | --- |
| Use the default automatic room | `mogra browser` |
| Create a second automatic room | `mogra start --room study --listen-port 17651` |
| Open that room in a fresh profile | `mogra browser --room study` |
| Stop the second room | `mogra stop --room study` |

## Check the session

1. Run `mogra status` to confirm the local listener is running.
2. Run `mogra browser`. A new blank window should appear. The command stays in the foreground.
3. To check a route, open a site you control. Use the [two-terminal publishing example](../README.md#publish-a-site) for a native test page.
4. Close the window to end that session. Starting a new browser discards the previous profile but keeps the room’s router state.

## What changes

| Boundary | Ordinary SOCKS app | Isolated Firefox |
| --- | --- | --- |
| Hostname resolution | Depends on app settings | SOCKS5 remote resolution, no host resolver files, Firefox DoH disabled |
| Direct IPv4 or IPv6 | App can use the host network | The namespace contains only loopback |
| UDP | Can bypass SOCKS | No external UDP route. WebRTC and HTTP/3 disabled |
| Fingerprinting | App defaults | Firefox Resist Fingerprinting and letterboxing requested. WebGL and geolocation disabled |
| Tracking state | Existing profile | Temporary private profile, first-party isolation and third-party cookie restrictions |
| Room exits | App decides whether to retry directly | The mounted gateway is tied to the original socket. Reopen the browser after a room restart |

The MOGRA daemon and its Tor and I2P processes remain outside the browser network namespace. They need network access. A web application can still send identifiers over the proxy. DNS carried as application data inside HTTPS cannot be distinguished from ordinary HTTPS here.

## Troubleshooting

| Symptom | Action |
| --- | --- |
| No room socket | Start an automatic room using this version. SSH profile rooms do not offer this gateway. |
| Wayland unavailable | Use a local Wayland session with an owner-only runtime directory and a standard wayland-N socket. X11 and remote desktop forwarding are unsupported. |
| Browser exits immediately | Check `command -v which`, native Firefox under `/usr/bin` and permitted user namespaces. Snap and Flatpak launchers are unsupported. Keep host access policies intact. |
| No page loads after restarting MOGRA | Close the old window and rerun the command for that room. |
| Video meetings, maps, sign-in or 3D pages fail | WebRTC, location, WebGL and cross-site storage restrictions can break these features. |

## Verification and limits

[Launcher test results](testing.md#browser) · [Headless Firefox results and runner warnings](testing.md#integration-checks)

The Linux lab uses an outer disconnected namespace, an inner loopback namespace and a synthetic SOCKS peer. It checks IPv4 and IPv6 routes for UDP and TCP ports 53 and 443. A fake page tests WebRTC, WebGL, timezone and a cookie across two headless Firefox launches. The fixture provisions namespaces with administrator privileges on restricted runners and checks that its browser helper runs under a non-root identity. This differs from the normal desktop launcher. A real Wayland window and packet-level observations need separate validation.

The profile can itself be recognizable. Screen characteristics, fonts, browser version, behavior, TLS, logins, timing and packet size can still link sessions. The Wayland compositor, local account and installed software are trusted. This mode does not change other apps, the host firewall, the IP pilot or other users' access to host loopback services. It does not defend against a compromised browser or host.

[Firefox fingerprinting controls](https://support.mozilla.org/en-US/kb/resist-fingerprinting) · [Bubblewrap manual](https://manpages.debian.org/trixie/bubblewrap/bwrap.1.en.html) · [Test source](../tests/browser_lab.py)
