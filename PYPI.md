![MOGRA · Route selected apps through Tor and I2P](https://raw.githubusercontent.com/s-i-a-r-r/mogra/main/docs/assets/mogra-banner.svg)

**Python service · 0.3.0**　[Production checklist](https://github.com/s-i-a-r-r/mogra/blob/main/docs/production.md)　[Install](https://github.com/s-i-a-r-r/mogra/blob/main/README.md#quick-start) · [Choose apps](https://github.com/s-i-a-r-r/mogra/blob/main/README.md#choose-your-apps) · [Platforms](https://github.com/s-i-a-r-r/mogra/blob/main/README.md#platforms) · [Tests](https://github.com/s-i-a-r-r/mogra/blob/main/README.md#test-results) · [Debug](https://github.com/s-i-a-r-r/mogra/blob/main/README.md#debug-a-connection) · [Publish a site](https://github.com/s-i-a-r-r/mogra/blob/main/README.md#publish-a-site)

MOGRA gives selected apps one local SOCKS5 address. It routes ordinary HTTPS and onion services through Tor. Native `.xsmog` sites use I2P and XSIAR. You can use your own routers, run a managed Linux room or reach that room over SSH.

![App selection, local routers, private SSH host and destinations](https://raw.githubusercontent.com/s-i-a-r-r/mogra/main/docs/assets/apps.svg)

## Android · MOGRA Pocket (separate download)

[Stable releases](https://github.com/s-i-a-r-r/mogra/releases) · [Setup and troubleshooting](https://github.com/s-i-a-r-r/mogra/blob/main/docs/android.md) · [Test evidence](https://github.com/s-i-a-r-r/mogra/blob/main/docs/testing.md)

![Choose coverage, a route and destinations](https://raw.githubusercontent.com/s-i-a-r-r/mogra/main/docs/assets/pocket.svg)

**The Python package contains no APK.** Pocket requires physical device testing and owner approval. [Verify the released APK and its certificate](https://github.com/s-i-a-r-r/mogra/blob/main/docs/android.md#verify-a-release-download) before installation. Earlier test builds use disposable signing keys.

**Android 10+ · ARM64 or x86-64.** Start a local Tor SOCKS provider or forward a private Linux room first. Pick a route and coverage, then tap **Start proxy**. Approve Android’s VPN prompt for browser, app or system coverage. Manual SOCKS5 also works with compatible apps.

| Mode | Upstream | Important limit |
| --- | --- | --- |
| Normal HTTPS | Pocket off | Normal app and OS behavior resumes. |
| HTTPS + MOGRA | Forwarded room | Public HTTPS only. The room uses Tor. |
| Tor | Local Tor | HTTPS and v3 onion. |
| Tor + MOGRA | Forwarded room | Adds native .xsmog through I2P and XSIAR. One Tor path. |

System-wide covers the current Android profile with an explicit upstream-app exclusion. Unsupported traffic such as UDP and literal IP connections can fail. Close affected apps before stopping. Android can restore ordinary networking immediately.

## Choose your apps

| I want to… | Choose | What changes |
| --- | --- | --- |
| Confine one Linux program | `mogra app -- curl --fail https://example.org/` | A temporary network has only loopback and the room bridge. A program ignoring SOCKS may fail. |
| Start fresh in Firefox | [`mogra browser`](https://github.com/s-i-a-r-r/mogra/blob/main/README.md#isolated-firefox) | Temporary profile, isolated network and restrictive preferences on compatible Linux desktops. |
| Use several existing apps | [Set SOCKS5 and proxy DNS in each](https://github.com/s-i-a-r-r/mogra/blob/main/README.md#other-apps) | Only requests that use the proxy follow MOGRA. |
| Separate work and personal sessions | [Two rooms](https://github.com/s-i-a-r-r/mogra/blob/main/README.md#other-apps) | Independent router processes and state on Linux. Use separate app profiles as well. |
| Use another device | [`mogra-client --ssh user@host`](https://github.com/s-i-a-r-r/mogra/blob/main/docs/apps.md#private-linux-host) | Encrypted transport to your own Linux host. That host sees your client IP and destinations. |
| Host a private site | [`mogra publish`](https://github.com/s-i-a-r-r/mogra/blob/main/README.md#publish-a-site) | A reusable address tied to the site's signing identity. |
| Route selected IP subnets | [Linux IP pilot](https://github.com/s-i-a-r-r/mogra/blob/main/README.md#optional-ip-pilot) | Two enrolled endpoints, three operator-supplied relays and explicit routes. |

**Coverage depends on the client.** Desktop SOCKS settings affect participating apps. Android VPN modes request routes for the chosen scope. There is no persistent kill switch. Accounts, cookies, timing and browser characteristics can identify you.

## Platforms

| Platform | What runs here | Evidence at `8a5d4ca` |
| --- | --- | --- |
| Linux | Managed service, client, isolated apps, Firefox, publisher and IP pilot | [42/42 and private network labs](https://github.com/s-i-a-r-r/mogra/blob/main/docs/testing.md) |
| Windows | Python client with local routers or OpenSSH | [6/6 client checks and install](https://github.com/s-i-a-r-r/mogra/actions/runs/52340636930/job/161882779560) |
| macOS | Python client with local routers or OpenSSH | [6/6 client checks and install](https://github.com/s-i-a-r-r/mogra/actions/runs/52340636930/job/161882779048) |
| Android | [Pocket APK](https://github.com/s-i-a-r-r/mogra/blob/main/docs/android.md) and [experimental Termux command line](https://github.com/s-i-a-r-r/mogra/blob/main/docs/apps.md#android-command-line) | [Coverage limits](https://github.com/s-i-a-r-r/mogra/blob/main/docs/android.md) · [Android 15 emulator passed](https://github.com/s-i-a-r-r/mogra/actions/runs/52340637041/job/161882778706) · Physical phones untested. |

The desktop client jobs use local test peers. Live private Tor, SSH, I2P and headless browser isolation are tested on Linux only. [Platform setup and limitations](https://github.com/s-i-a-r-r/mogra/blob/main/docs/apps.md)

## How it works

![Public HTTPS uses a Tor exit. Onion services use Tor rendezvous. Native .xsmog sites use I2P and XSIAR. The separate Linux IP pilot uses three SSH relays.](https://raw.githubusercontent.com/s-i-a-r-r/mogra/main/docs/assets/routes.svg)

| Route | Advantage | Boundary |
| --- | --- | --- |
| Public HTTPS | Uses a Tor exit without a separate browser proxy setting for every site. | Port 443 and a TLS handshake are required. The app verifies certificates. |
| v3 onion | Reaches a Tor service without a public exit. | Copy the full onion name. The site still receives application data. |
| Native `.xsmog` | The name pins a signing key and locates the I2P destination. | Requires I2P SAM and XSIAR. These sites do not travel through Tor. |
| SSH to your room | Lets several devices use the same private Linux host. | Adds a trusted host before the selected route. A local Tor route alone gains no extra XSIAR layer. |

### MOGRA, Tor, VPNs and Lokinet

| Choice | Traffic selected by | What it adds |
| --- | --- | --- |
| Tor SOCKS | App proxy settings | Tor circuits for compatible TCP streams and onion services. |
| MOGRA on top of Tor | App settings or a Linux launcher | One endpoint for Tor and optional native sites, separate rooms and an isolated launcher. |
| System VPN | OS routes and VPN policy | May carry device-wide IP and UDP. Coverage depends on its DNS and split-tunnel rules. |
| MOGRA IP pilot | Operator-enrolled prefixes | Private Linux TUN tests for IPv4, IPv6 and UDP. No public exit network. |
| Lokinet comparison | [Feature matrix](https://github.com/s-i-a-r-r/mogra/blob/main/docs/network-comparison.md) | Compares IP routes, exits, names and deployment. No interoperability or performance ranking was tested. |

## Quick start

**1 · Install** on Debian or Ubuntu with Python 3.11+ once 0.3.0 is published. Until then use [the source installation](https://github.com/s-i-a-r-r/mogra/blob/main/README.md#quick-start). [Windows, macOS and Android instructions](https://github.com/s-i-a-r-r/mogra/blob/main/docs/apps.md#platform-setup)

```sh
sudo apt-get install tor i2pd python3-venv
python3 -m venv .venv
. .venv/bin/activate
python -m pip install mogra-service==0.3.0
```

**2 · Start** as your normal user. Upgrading an active room? Close its browser, run `mogra stop`, then restart the room to create its new socket.

```sh
mogra service start
mogra status
mogra doctor
```

**3 · Choose how to connect**

### One program or an existing Tor service

| Goal | Run |
| --- | --- |
| Confine a Linux program in the running room | `sudo apt-get install bubblewrap` once, then `mogra app -- curl --fail https://example.org/` |
| Use existing local Tor instead of starting a room | `mogra-client --tor-port 9050` |
| Include native sites with an existing SAM listener | `mogra-client --tor-port 9050 --sam-port 7656` |
| Verify the foreground listener from another terminal | `mogra-client --check` |

Choose one listener per port. Replace example router ports with your actual settings. Use a dedicated local Tor SOCKS listener with `IsolateSOCKSAuth`. Foreground clients stop with Ctrl+C. [Examples, including SSH and Wayland](https://github.com/s-i-a-r-r/mogra/blob/main/docs/apps.md)

### Isolated Firefox

![Firefox passes names to the room over SOCKS. The browser has no external DNS or UDP route. Fingerprinting remains possible.](https://raw.githubusercontent.com/s-i-a-r-r/mogra/main/docs/assets/browser.svg)

On a compatible Debian 13 Wayland desktop, use native Firefox ESR and Bubblewrap.

```sh
sudo apt-get install bubblewrap firefox-esr
mogra browser
```

Each launch gets a temporary profile. **Downloads and browser state disappear when the session closes.** WebRTC and WebGL are disabled. Sign-ins, timing and browser characteristics can still identify you.

[Requirements and troubleshooting](https://github.com/s-i-a-r-r/mogra/blob/main/docs/browser.md)

### Other apps

Select **SOCKS5 → 127.0.0.1 → 17650 → proxy DNS**. Apply this separately to each app. Disable proxy bypasses. The app can still use the device network independently.

![Select SOCKS5, host 127.0.0.1, port 17650, and enable proxy DNS.](https://raw.githubusercontent.com/s-i-a-r-r/mogra/main/docs/assets/settings.svg)

| Goal | Command |
| --- | --- |
| Check the listener | `mogra status` |
| Start a separate room | `mogra start --room work --listen-port 17651` |
| Stop that room | `mogra stop --room work` |
| Stop the default room | `mogra stop` |

**Running** means the local listener is ready. A successful fetch confirms that destination. Allow time for the first circuit or tunnel to form.

## Publish a site

With the default room running, activate the same virtual environment in two terminals. Leave both commands running.

| Terminal | Command |
| --- | --- |
| A · Serve a fixed page | `python -m mogra.demo_origin` |
| B · Publish it | `mogra publish --name portal --origin-port 8080` |

Copy the **full printed hostname** into your configured browser with `http://` in front. The page should say **Hello from MOGRA**. The local label `portal` lets you reuse the address.

![The first 52 characters identify the publisher key. The next 52 locate the I2P destination. Each endpoint creates two recipient pairs and one signing pair per connection.](https://raw.githubusercontent.com/s-i-a-r-r/mogra/main/docs/assets/keys.svg)

The persistent publisher signer is separate from the six fresh pairs. Anyone who can read the saved identity and its unlock material can reuse it. [Key lifetimes and backups](https://github.com/s-i-a-r-r/mogra/blob/main/docs/handbook.md#keys-and-connections)

## Test results

**42 distinct Python tests at `8a5d4ca`** · [Recorded GitHub run](https://github.com/s-i-a-r-r/mogra/actions/runs/52340636930) · [Current Actions](https://github.com/s-i-a-r-r/mogra/actions/workflows/mogra.yml)

| Linux test group | Passed | What the checks cover |
| --- | ---: | --- |
| Privacy | 13/13 | DNS, UDP refusal, routing, credentials, metadata, files, capacity and errors |
| Browser | 6/6 | Proxy preferences, mounts, interface and display checks |
| Portable client | 6/6 | Port validation, SSH options, name handling, refusals, router loss and doctor |
| IP links | 5/5 | IPv4, IPv6, route selection, packet policy and peer identity |
| Selected apps | 4/4 | Clean proxy settings, program arguments, allowed paths and missing rooms |
| Native sites | 3/3 | XSIAR exchange, wrong pin and missing route |
| Tor recovery | 3/3 | Restart budget, stop during backoff and stop during launch |
| Service | 2/2 | Names, signed profiles, three SSH relays, restart and transport loss |

[View all 42 individual test outcomes](https://github.com/s-i-a-r-r/mogra/blob/main/docs/testing.md#individual-tests)

### Integration results

| Test | Observed in the Linux lab |
| --- | --- |
| Private Tor | ✅ v3 page and signed alias, automatic and portable clients |
| Forwarded room | ✅ OpenSSH reached the expected test page through a loopback port |
| I2P and XSIAR | ✅ 36 kB page across separate routers in an isolated network |
| App confinement | ✅ curl received the synthetic page through SOCKS with only loopback available |
| Headless Firefox | ✅ Two sessions, synthetic name, cookie separation, WebRTC, WebGL and timezone checks |
| Network boundaries | ✅ No external IPv4 or IPv6 TCP or UDP route in the disconnected lab |
| TUN pilot | ✅ Ping, HTTP, UDP echo and disconnect behavior for IPv4 and IPv6 |
| Automatic startup | ✅ Start, status, forced Tor exit, replacement SOCKS handshake, stop and restart |

[Evidence and reproduction](https://github.com/s-i-a-r-r/mogra/blob/main/docs/testing.md) · [Package checks](https://github.com/s-i-a-r-r/mogra/blob/main/docs/testing.md#package-checks) · [Open risks](https://github.com/s-i-a-r-r/mogra/blob/main/docs/testing.md#unverified-areas)

An earlier Tor fixture timed out and passed on rerun. Graphical Wayland sessions, real-device packet captures, complete fingerprint resistance and public-network performance remain unverified. These checks do not establish anonymity.

## Ordinary proxy boundaries

![Only configured SOCKS TCP and proxy-resolved names follow these routes. Other apps, UDP, local DNS, logins and cookies remain outside proxy control.](https://raw.githubusercontent.com/s-i-a-r-r/mogra/main/docs/assets/coverage.svg)

Use a trusted single-user host. Local programs can reach SOCKS and SAM. Keep HTTPS certificate checks enabled. **No live packet capture was performed in the offline review.**

## Debug a connection

| Symptom | Run or check | What to do next |
| --- | --- | --- |
| No command | `python -m pip show mogra-service` | Activate the same environment used for installation. |
| Stopped | `mogra status --room work` | Use the intended room. Install Tor and i2pd for managed rooms. |
| Connection refused | `mogra doctor --listen-port 17650` | Match the app port. A successful greeting checks only the listener. |
| Proxy replies but site fails | Verify SOCKS5 hostname resolution and HTTPS on 443. | Check Tor bootstrap and the full destination name. Keep certificate checks enabled. |
| App cannot connect in isolation | Check SOCKS support, Bubblewrap permissions and the executable path. | Use an installed program under /usr. Unproxied traffic cannot reach an external route from the namespace. |
| SSH rejects the host | Verify its host key independently. | Keep strict host checks enabled. Verify the room on the host. |
| Native site fails | Check the complete hostname and active publisher. | Confirm the origin port, SAM and I2P tunnel readiness. |
| Suspected leak | Stop that app and test with a synthetic marker on your own isolated site. | Keep captures local. Remove keys, addresses, cookies and paths before sharing diagnostics. |

[Step-by-step diagnosis](https://github.com/s-i-a-r-r/mogra/blob/main/docs/apps.md#diagnose) · [Service handbook](https://github.com/s-i-a-r-r/mogra/blob/main/docs/handbook.md) · [Manual](https://github.com/s-i-a-r-r/mogra/blob/main/man/mogra.1) · [Audit results](https://github.com/s-i-a-r-r/mogra/blob/main/docs/privacy-audit.md) · [Test plan](https://github.com/s-i-a-r-r/mogra/blob/main/docs/privacy-audit-plan.md) · [Changes](https://github.com/s-i-a-r-r/mogra/blob/main/CHANGELOG.md)

## Optional IP pilot

Two enrolled Linux endpoints exchange selected IP packets over three operator-managed SSH relays. XSIAR authenticates the endpoints. Operators supply the relays, TUN devices and routes. Device-wide DNS and a kill switch are outside this pilot.

[Operator guide](https://github.com/s-i-a-r-r/mogra/blob/main/docs/ip-pilot.md) · [Signed SSH profiles](https://github.com/s-i-a-r-r/mogra/blob/main/SSH-PROFILES.md) · [Feature comparison](https://github.com/s-i-a-r-r/mogra/blob/main/docs/network-comparison.md) · [XSIAR](https://github.com/s-i-a-r-r/xsiar)
