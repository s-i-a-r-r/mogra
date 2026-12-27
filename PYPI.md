![MOGRA • Linux networking with Tor, I2P and XSIAR](https://raw.githubusercontent.com/s-i-a-r-r/mogra/main/docs/assets/mogra-banner.svg)

**Linux · Python 3.11+ · 0.3.0a3 alpha**　 [Quick start](https://github.com/s-i-a-r-r/mogra/blob/main/README.md#quick-start) · [Publish](https://github.com/s-i-a-r-r/mogra/blob/main/README.md#publish-a-site) · [IP pilot](https://github.com/s-i-a-r-r/mogra/blob/main/docs/ip-pilot.md) · [Tests](https://github.com/s-i-a-r-r/mogra/blob/main/docs/testing.md) · [Privacy review](https://github.com/s-i-a-r-r/mogra/blob/main/docs/privacy-audit.md)

Start one local proxy. MOGRA chooses Tor or I2P from the address you open.

| I want to… | Use | What to expect |
| --- | --- | --- |
| Browse in a fresh Firefox session | [Isolated Firefox](https://github.com/s-i-a-r-r/mogra/blob/main/README.md#isolated-firefox) | Temporary profile on a compatible Wayland desktop |
| Use an existing app | [SOCKS5 settings](https://github.com/s-i-a-r-r/mogra/blob/main/README.md#other-apps) | Configure each app and its DNS separately |
| Host a page | [Publish a site](https://github.com/s-i-a-r-r/mogra/blob/main/README.md#publish-a-site) | A persistent `.xsmog` address |

![Public HTTPS uses a Tor exit. Onion services use Tor rendezvous. Native .xsmog sites use I2P and XSIAR. The separate Linux IP pilot uses three SSH relays.](https://raw.githubusercontent.com/s-i-a-r-r/mogra/main/docs/assets/routes.svg)

## Quick start

**1 · Install** on Debian or Ubuntu using the prerelease below.

```sh
sudo apt-get install tor i2pd python3-venv
python3 -m venv .venv
. .venv/bin/activate
python -m pip install mogra-service==0.3.0a3
```

**2 · Start** as your normal user. Upgrading an active room? Close its browser, run `mogra stop`, then restart the room to create its new socket.

```sh
mogra service start
mogra status
```

**3 · Choose how to connect**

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

Configure each app separately. These settings alone leave direct network access available.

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

**0.3.0a3 · 29 distinct tests passed** in each of three runs covering loopback, private Tor and the installed wheel.

| Test group | Passed | Coverage |
| --- | ---: | --- |
| [Privacy](https://github.com/s-i-a-r-r/mogra/blob/main/docs/testing.md#privacy) | 13/13 | Routing, metadata, local state and failures |
| [Browser](https://github.com/s-i-a-r-r/mogra/blob/main/docs/testing.md#browser) | 6/6 | Firefox settings, isolation and startup |
| [IP links](https://github.com/s-i-a-r-r/mogra/blob/main/docs/testing.md#ip-links) | 5/5 | IPv4, IPv6, peers and route policy |
| [Native sites](https://github.com/s-i-a-r-r/mogra/blob/main/docs/testing.md#native-sites) | 3/3 | XSIAR exchange, site identity and route failure |
| [Service](https://github.com/s-i-a-r-r/mogra/blob/main/docs/testing.md#service) | 2/2 | Onion names, SSH relays and lifecycle |

[All 29 results](https://github.com/s-i-a-r-r/mogra/blob/main/docs/testing.md#individual-tests) · [Integration checks](https://github.com/s-i-a-r-r/mogra/blob/main/docs/testing.md#integration-checks) · [Package checks](https://github.com/s-i-a-r-r/mogra/blob/main/docs/testing.md#package-checks) · [What remains untested](https://github.com/s-i-a-r-r/mogra/blob/main/docs/testing.md#unverified-areas)

The separate Linux labs passed for headless Firefox, private Tor, isolated I2P and both TUN address families. Graphical Wayland sessions and live packet captures remain unverified.

## Ordinary proxy boundaries

![Only configured SOCKS TCP and proxy-resolved names follow these routes. Other apps, UDP, local DNS, logins and cookies remain outside proxy control.](https://raw.githubusercontent.com/s-i-a-r-r/mogra/main/docs/assets/coverage.svg)

Use a trusted single-user host. Local programs can reach SOCKS and SAM. Keep HTTPS certificate checks enabled. **No live packet capture was performed in the offline review.**

| If you see | Check first |
| --- | --- |
| Stopped | Install Tor and i2pd. Check the room and port. |
| Public page fails | Use HTTPS on 443 with proxy DNS. |
| Native site fails | Recopy the entire address. Check both publisher terminals. |
| Router exits | Check installation, private state permissions and free space. |

[Service handbook](https://github.com/s-i-a-r-r/mogra/blob/main/docs/handbook.md) · [Manual](https://github.com/s-i-a-r-r/mogra/blob/main/man/mogra.1) · [Audit results](https://github.com/s-i-a-r-r/mogra/blob/main/docs/privacy-audit.md) · [Test plan](https://github.com/s-i-a-r-r/mogra/blob/main/docs/privacy-audit-plan.md) · [Changes](https://github.com/s-i-a-r-r/mogra/blob/main/CHANGELOG.md)

## Optional IP pilot

Two enrolled Linux endpoints exchange selected IP packets over three operator-managed SSH relays. XSIAR authenticates the endpoints. Operators supply the relays, TUN devices and routes. Device-wide DNS and a kill switch are outside this pilot.

[Operator guide](https://github.com/s-i-a-r-r/mogra/blob/main/docs/ip-pilot.md) · [Signed SSH profiles](https://github.com/s-i-a-r-r/mogra/blob/main/SSH-PROFILES.md) · [Feature comparison](https://github.com/s-i-a-r-r/mogra/blob/main/docs/network-comparison.md) · [XSIAR](https://github.com/s-i-a-r-r/xsiar)
