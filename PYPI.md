![MOGRA · Tor and I2P routing for selected apps](https://raw.githubusercontent.com/s-i-a-r-r/mogra/main/docs/assets/mogra-banner.svg)

[Android APK](https://github.com/s-i-a-r-r/mogra/blob/main/README.md#android) · [Linux install](https://github.com/s-i-a-r-r/mogra/blob/main/README.md#quick-start) · [Platforms](https://github.com/s-i-a-r-r/mogra/blob/main/README.md#platforms) · [Choose apps](https://github.com/s-i-a-r-r/mogra/blob/main/README.md#choose-your-apps) · [Routes](https://github.com/s-i-a-r-r/mogra/blob/main/README.md#how-it-works) · [Publish a site](https://github.com/s-i-a-r-r/mogra/blob/main/README.md#publish-a-site) · [Troubleshooting](https://github.com/s-i-a-r-r/mogra/blob/main/README.md#debug-a-connection)

**MOGRA routes selected apps through one local SOCKS5 proxy.** Use Tor for public HTTPS and onion services, or I2P and XSIAR for native `.xsmog` sites. A **room** keeps its own routers, settings and session state.

![HTTPS through a Tor exit, onion services through Tor rendezvous and native sites through I2P with XSIAR](https://raw.githubusercontent.com/s-i-a-r-r/mogra/main/docs/assets/routes.svg)

## Platforms

| Platform | What to use | Setup |
| --- | --- | --- |
| Android 10+ | Pocket for a browser, one app or the current profile | [Download APK](https://github.com/s-i-a-r-r/mogra/releases/download/v0.3.0/MOGRA-Pocket-0.3.0.apk) |
| Linux | Managed rooms, isolated apps, Firefox, site hosting or the portable client | [Quick start](https://github.com/s-i-a-r-r/mogra/blob/main/README.md#quick-start) |
| Windows | Portable client with local routers or a private Linux host | [PowerShell](https://github.com/s-i-a-r-r/mogra/blob/main/docs/apps.md#platform-setup) |
| macOS | Portable client with local routers or a private Linux host | [Terminal](https://github.com/s-i-a-r-r/mogra/blob/main/docs/apps.md#platform-setup) |

[GitHub releases](https://github.com/s-i-a-r-r/mogra/releases) · [Platform instructions](https://github.com/s-i-a-r-r/mogra/blob/main/docs/apps.md#platform-setup)

## Android

**[Download MOGRA Pocket 0.3.0](https://github.com/s-i-a-r-r/mogra/releases/download/v0.3.0/MOGRA-Pocket-0.3.0.apk)** · [SHA256SUMS](https://github.com/s-i-a-r-r/mogra/releases/download/v0.3.0/SHA256SUMS) · [Verify the APK](https://github.com/s-i-a-r-r/mogra/blob/main/docs/android.md#verify-a-release-download)

![Pocket routes for an Android browser, one app or the current profile](https://raw.githubusercontent.com/s-i-a-r-r/mogra/main/docs/assets/pocket.svg)

1. **Start the connection.** Use a local Tor SOCKS provider for HTTPS and onion sites. For native `.xsmog` sites, [forward a private Linux room](https://github.com/s-i-a-r-r/mogra/blob/main/docs/android.md#forwarded-linux-room).
2. **Choose a route and coverage.** Select Browser, One app or System-wide. For System-wide, exclude the app running Tor or SSH. Its traffic stays outside the VPN.
3. **Tap Start proxy** and approve Android’s VPN prompt. Wait for **VPN active**. Close the selected apps before stopping because Android can restore ordinary networking immediately.

[Route settings and manual SOCKS5](https://github.com/s-i-a-r-r/mogra/blob/main/docs/android.md) · [Android troubleshooting](https://github.com/s-i-a-r-r/mogra/blob/main/docs/android.md#3--diagnose) · [Release notes](https://github.com/s-i-a-r-r/mogra/releases/tag/v0.3.0)

## Quick start

On Debian or Ubuntu, open the [MOGRA source directory](https://github.com/s-i-a-r-r/mogra) in a terminal. Use Python 3.11 or newer.

**1 · Install the service**

```sh
sudo apt-get install tor i2pd python3-venv
python3 -m venv .venv
. .venv/bin/activate
python -m pip install .
```

**2 · Start a room** as your normal user.

```sh
mogra service start
mogra status
mogra doctor
```

**3 · Connect an app.** Select SOCKS5, enter `127.0.0.1` and port `17650`, and enable proxy DNS. Disable proxy bypasses in that app.

![SOCKS5 settings with hostname resolution through the proxy enabled](https://raw.githubusercontent.com/s-i-a-r-r/mogra/main/docs/assets/settings.svg)

**Running** means the local listener is ready. Open a site you control to check the full route. The first Tor circuit or I2P tunnel can take time to form.

## Choose your apps

| Goal | How to connect |
| --- | --- |
| One Linux program | Install `bubblewrap`, then run `mogra app -- curl --fail https://example.org/` in an active room. |
| A fresh Firefox session | Launch [isolated Firefox](https://github.com/s-i-a-r-r/mogra/blob/main/README.md#isolated-firefox) with `mogra browser`. |
| Several existing apps | Apply the [SOCKS5 settings](https://github.com/s-i-a-r-r/mogra/blob/main/README.md#quick-start) to each app separately. |
| Separate work and personal sessions | Start [another room](https://github.com/s-i-a-r-r/mogra/blob/main/README.md#other-apps) on a different port. Use a separate app profile for each. |
| An existing Tor provider | Run `mogra-client --tor-port 9050` with a dedicated Tor SOCKS listener. [Local router settings](https://github.com/s-i-a-r-r/mogra/blob/main/docs/apps.md#local-routers) |
| A private Linux host | Run `mogra-client --ssh user@host` with [OpenSSH and a verified host key](https://github.com/s-i-a-r-r/mogra/blob/main/docs/apps.md#private-linux-host). The host sees your IP and destinations. |

Choose one listener per port. Each portable client runs in the foreground. Use `mogra-client --check` in another terminal to check it and Ctrl+C in the original terminal to stop it.

### Isolated Firefox

On a Debian 13 Wayland desktop with an active room, run

```sh
sudo apt-get install bubblewrap firefox-esr
mogra browser
```

![Firefox uses a fresh profile and reaches the room over its private socket](https://raw.githubusercontent.com/s-i-a-r-r/mogra/main/docs/assets/browser.svg)

**Downloads and browser state disappear when the session closes.** The launcher disables WebRTC and WebGL. Accounts, cookies, timing and browser characteristics can still identify you. [Firefox requirements](https://github.com/s-i-a-r-r/mogra/blob/main/docs/browser.md)

### Other apps

| Manage rooms | Command |
| --- | --- |
| Start a work room | `mogra start --room work --listen-port 17651` |
| Check the work room | `mogra status --room work` |
| Stop the work room | `mogra stop --room work` |
| Stop the default room | `mogra stop` |

Point work apps at port `17651` and personal apps at `17650`. Close connected apps before stopping their room. An app that bypasses the proxy can still use the device network.

## How it works

| Destination | Route | What you need |
| --- | --- | --- |
| HTTPS | Tor exit to the public site | TLS on port 443 with certificate checks enabled |
| `.onion` | Tor rendezvous with the service | The complete v3 address |
| `.xsmog` | I2P transport with XSIAR authentication | The full address and a room with I2P, or a client with SAM enabled |

![The proxy handles SOCKS TCP and names sent through SOCKS. Direct DNS, UDP and traffic from other apps remain outside its control.](https://raw.githubusercontent.com/s-i-a-r-r/mogra/main/docs/assets/coverage.svg)

Use a trusted single-user host. Other local programs can reach SOCKS and SAM. For an existing Tor provider, adding MOGRA gives you app selection and access to native sites when configured. Public HTTPS still uses one Tor path.

| Connection | What selects the traffic |
| --- | --- |
| Tor SOCKS | Each app decides which TCP connections it sends to Tor. |
| MOGRA | App settings or a Linux launcher select traffic. The destination determines whether it goes through Tor or I2P. |
| System VPN | Operating system routes and VPN policy determine which apps and protocols use the tunnel. |

[Lokinet feature comparison](https://github.com/s-i-a-r-r/mogra/blob/main/docs/network-comparison.md) · [Routing and app coverage](https://github.com/s-i-a-r-r/mogra/blob/main/docs/apps.md)

## Publish a site

Start a local page and publish it through the default room. Activate the same virtual environment in both terminals and leave both commands running.

| Terminal | Command |
| --- | --- |
| A · Local page | `python -m mogra.demo_origin` |
| B · Publisher | `mogra publish --name portal --origin-port 8080` |

Open the full printed hostname with `http://` in your configured browser. The page should say **Hello from MOGRA**. Reuse the label `portal` with the same saved identity to keep the address.

![A native address combines publisher and destination hashes. Each connection uses six fresh key pairs.](https://raw.githubusercontent.com/s-i-a-r-r/mogra/main/docs/assets/keys.svg)

Protect the saved publisher identity and its unlock material. Anyone with both can reuse that identity. [Keys and backups](https://github.com/s-i-a-r-r/mogra/blob/main/docs/handbook.md#keys-and-connections)

## Debug a connection

| Symptom | What to check |
| --- | --- |
| Command missing | Activate the installation environment and run `python -m pip show mogra-service`. |
| Connection refused | Run `mogra status` and `mogra doctor --listen-port 17650`. Match the app’s proxy port to the room. |
| Tor stopped | Wait for [automatic recovery](https://github.com/s-i-a-r-r/mogra/blob/main/docs/apps.md#when-tor-stops-intermittently). If the room stopped, check Tor and i2pd, then run `mogra service start`. Check any interrupted transaction before retrying. |
| Proxy responds but the site fails | Enable proxy DNS, check the full name and allow time for Tor to connect. Public sites require HTTPS on port 443. |
| Isolated app cannot connect | Check SOCKS support, Bubblewrap permissions and the executable path under `/usr`. |
| SSH rejects the host | Verify the host key independently and check the remote room. Keep strict host checks enabled. |
| Native site unavailable | Confirm the publisher is running, the origin port matches and the I2P tunnel is ready. |
| Unexpected direct traffic | Close the app. Check bypass settings and DNS with a synthetic request to your own site. Keep captures private. |

[Detailed diagnosis](https://github.com/s-i-a-r-r/mogra/blob/main/docs/apps.md#diagnose) · [Handbook](https://github.com/s-i-a-r-r/mogra/blob/main/docs/handbook.md) · [Command manual](https://github.com/s-i-a-r-r/mogra/blob/main/man/mogra.1) · [Test results](https://github.com/s-i-a-r-r/mogra/blob/main/docs/testing.md) · [Privacy review](https://github.com/s-i-a-r-r/mogra/blob/main/docs/privacy-audit.md) · [XSIAR](https://github.com/s-i-a-r-r/xsiar)
