![MOGRA • Linux networking with Tor, I2P and XSIAR](docs/assets/mogra-banner.svg)

**Linux · Python 3.11+ · 0.3.0a3 alpha**　 [Quick start](#quick-start) · [Publish](#publish-a-site) · [IP pilot](docs/ip-pilot.md) · [Tests](docs/testing.md) · [Privacy review](docs/privacy-audit.md)

Start one local proxy. MOGRA chooses Tor or I2P from the address you open.

| I want to… | Use | What to expect |
| --- | --- | --- |
| Browse in a fresh Firefox session | [Isolated Firefox](#isolated-firefox) | Temporary profile on a compatible Wayland desktop |
| Use an existing app | [SOCKS5 settings](#other-apps) | Configure each app and its DNS separately |
| Host a page | [Publish a site](#publish-a-site) | A persistent `.xsmog` address |

![Public HTTPS uses a Tor exit. Onion services use Tor rendezvous. Native .xsmog sites use I2P and XSIAR. The separate Linux IP pilot uses three SSH relays.](docs/assets/routes.svg)

## Quick start

**1 · Install** on Debian or Ubuntu from this source directory.

```sh
sudo apt-get install tor i2pd python3-venv
python3 -m venv .venv
. .venv/bin/activate
python -m pip install .
```

**2 · Start** as your normal user. Upgrading an active room? Close its browser, run `mogra stop`, then restart the room to create its new socket.

```sh
mogra service start
mogra status
```

**3 · Choose how to connect**

### Isolated Firefox

![Firefox passes names to the room over SOCKS. The browser has no external DNS or UDP route. Fingerprinting remains possible.](docs/assets/browser.svg)

On a compatible Debian 13 Wayland desktop, use native Firefox ESR and Bubblewrap.

```sh
sudo apt-get install bubblewrap firefox-esr
mogra browser
```

Each launch gets a temporary profile. **Downloads and browser state disappear when the session closes.** WebRTC and WebGL are disabled. Sign-ins, timing and browser characteristics can still identify you.

[Requirements and troubleshooting](docs/browser.md)

### Other apps

Configure each app separately. These settings alone leave direct network access available.

![Select SOCKS5, host 127.0.0.1, port 17650, and enable proxy DNS.](docs/assets/settings.svg)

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

![The first 52 characters identify the publisher key. The next 52 locate the I2P destination. Each endpoint creates two recipient pairs and one signing pair per connection.](docs/assets/keys.svg)

The persistent publisher signer is separate from the six fresh pairs. Anyone who can read the saved identity and its unlock material can reuse it. [Key lifetimes and backups](docs/handbook.md#keys-and-connections)

## Test results

**0.3.0a3 · 29 distinct tests passed** in each of three runs covering loopback, private Tor and the installed wheel.

| Test group | Passed | Coverage |
| --- | ---: | --- |
| [Privacy](docs/testing.md#privacy) | 13/13 | Routing, metadata, local state and failures |
| [Browser](docs/testing.md#browser) | 6/6 | Firefox settings, isolation and startup |
| [IP links](docs/testing.md#ip-links) | 5/5 | IPv4, IPv6, peers and route policy |
| [Native sites](docs/testing.md#native-sites) | 3/3 | XSIAR exchange, site identity and route failure |
| [Service](docs/testing.md#service) | 2/2 | Onion names, SSH relays and lifecycle |

[All 29 results](docs/testing.md#individual-tests) · [Integration checks](docs/testing.md#integration-checks) · [Package checks](docs/testing.md#package-checks) · [What remains untested](docs/testing.md#unverified-areas)

The separate Linux labs passed for headless Firefox, private Tor, isolated I2P and both TUN address families. Graphical Wayland sessions and live packet captures remain unverified.

## Ordinary proxy boundaries

![Only configured SOCKS TCP and proxy-resolved names follow these routes. Other apps, UDP, local DNS, logins and cookies remain outside proxy control.](docs/assets/coverage.svg)

Use a trusted single-user host. Local programs can reach SOCKS and SAM. Keep HTTPS certificate checks enabled. **No live packet capture was performed in the offline review.**

| If you see | Check first |
| --- | --- |
| Stopped | Install Tor and i2pd. Check the room and port. |
| Public page fails | Use HTTPS on 443 with proxy DNS. |
| Native site fails | Recopy the entire address. Check both publisher terminals. |
| Router exits | Check installation, private state permissions and free space. |

[Service handbook](docs/handbook.md) · [Manual](man/mogra.1) · [Audit results](docs/privacy-audit.md) · [Test plan](docs/privacy-audit-plan.md) · [Changes](CHANGELOG.md)

## Optional IP pilot

Two enrolled Linux endpoints exchange selected IP packets over three operator-managed SSH relays. XSIAR authenticates the endpoints. Operators supply the relays, TUN devices and routes. Device-wide DNS and a kill switch are outside this pilot.

[Operator guide](docs/ip-pilot.md) · [Signed SSH profiles](SSH-PROFILES.md) · [Feature comparison](docs/network-comparison.md) · [XSIAR](https://github.com/s-i-a-r-r/xsiar)
