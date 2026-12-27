<h1 align="center"><img src="docs/assets/mogra-banner.svg" alt="MOGRA — private networking for Linux" width="100%"></h1>

**MOGRA** gives Linux apps one local proxy for public HTTPS, Tor onion services and native `.xsmog` sites. It starts Tor and I2P and uses the [XSIAR library](https://github.com/s-i-a-r-r/xsiar) to verify native publishers and encrypt site traffic. Keys are generated automatically.

[Start browsing](#start-browsing) · [Publish a site](#publish-a-native-xsmog-site) · [Try the IP pilot](#development-ip-pilot) · [Troubleshooting](docs/handbook.md#troubleshoot-a-connection)

## Choose your route

![Public HTTPS uses Tor exits, onion services use Tor rendezvous, native .xsmog sites use I2P and XSIAR, and the optional IP pilot uses three enrolled SSH relays.](docs/assets/routes.svg)

A normal HTTPS URL uses a Tor exit. A publisher that offers a private site shares its full `.onion` or `.xsmog` address. For `.xsmog`, MOGRA requests three-hop inbound and outbound I2P tunnels. The first request can take several minutes while the routers discover peers and build tunnels.

## Start browsing

From the root of the MOGRA repository on Debian or Ubuntu with Python 3.11 or newer:

```sh
sudo apt-get install tor i2pd python3-venv
python3 -m venv .venv
. .venv/bin/activate
python -m pip install .
mogra service start
mogra status
curl --noproxy '' --proxy socks5h://127.0.0.1:17650 https://example.org/
```

In a SOCKS-aware application, select SOCKS5 at `127.0.0.1:17650` and enable **proxy DNS through SOCKS5**. The status command reports the local listener. A successful request confirms reachability to that particular destination. Each room uses an independent pair of processes and separate persistent router state. For example, run `mogra start --room work --listen-port 17651`.

When you finish browsing, run `mogra stop`.

<details>
<summary>Connection isolation and public HTTPS requirements</summary>

MOGRA requests distinct Tor circuit isolation for each destination in each room. For native sites it creates a transient I2P visitor destination for each connection. A failed identity check or unavailable overlay fails the request. The proxy has no direct-network fallback. Public TCP requires port 443 and a TLS ClientHello before the proxy forwards application bytes. Use HTTPS with normal certificate verification for public browsing.

</details>

## Publish a native .xsmog site

Start a web server on the same machine, listening only on loopback. With MOGRA running, use a second terminal:

```sh
mogra publish --name portal --origin-port 8080
```

Keep the publisher running. It prints a shareable address of the form `<site-key-hash>.<i2p-destination-hash>.xsmog`. Both parts are 52-character base32 strings. Open `http://<printed-address>/` through MOGRA. The embedded site-key hash pins the XSIAR signing identity, and the destination hash selects the I2P service. The operator's `--name` is a local label. This address works independently of Tor, public DNS and a MOGRA name registry. On restart, the same label in the same room reuses the site identity. Configure your origin to accept the printed hostname. To serve an HTTPS origin, use `--site-port 443` and a certificate your client trusts for that name.

## Development IP pilot

**0.3.0a1 · Private Linux deployment.** Two enrolled endpoints can exchange IP traffic through three operator-managed SSH relays. XSIAR authenticates the endpoints and protects the packets. The [one-machine walkthrough](docs/ip-pilot.md#private-trial-on-one-linux-machine) creates temporary relays so you can try it without renting hosts.

| To explore | Open |
| --- | --- |
| Browsing, publishing and key lifetimes | [Illustrated service handbook](docs/handbook.md) |
| Private IP setup and packet flow | [Operator guide](docs/ip-pilot.md) |
| IPv4 and IPv6 ping, HTTP, UDP and disconnect tests | [Verified Linux test run](https://github.com/s-i-a-r-r/mogra/actions/runs/52116207902) |
| Implemented features and remaining work | [Lokinet comparison](docs/network-comparison.md) |
| Commands, options and examples | [Unix manual](man/mogra.1) |

## Where encryption begins and ends

**Each native .xsmog connection generates four fresh XSIAR recipient key pairs**, two on the visitor and two on the publisher. Each endpoint also generates one signing pair. The publisher signs a handshake binding the ephemeral public keys, requested hostname and port. The visitor checks this against the address before sending application data. Each direction sends signed and encrypted XSIAR records bound to the handshake, direction and sequence number, with an authenticated end marker. Both recipient keys belong to the same endpoint. This is an experimental transport integration with no independent security audit.

I2P supplies multi-hop routing. Website content is clear inside the visiting application, at the publisher's MOGRA process and at its local web server. On the public web the website can identify signed-in users, and a Tor exit can observe destinations and timing. Cookies, compromised endpoints, traffic correlation and browser fingerprinting can identify users. MOGRA covers TCP sent through its proxy. Other device traffic, browser DNS bypasses and UDP need separate controls. Use on a trusted single-user machine because local processes can access the loopback proxy and SAM interface.

<details>
<summary>Identity storage, backups and older SSH profiles</summary>

The publisher identity is stored in a mode-0600 file under `$XDG_STATE_HOME/mogra/<room>` (default `~/.local/state/mogra`). Unattended startup means the local account can read its unlocking material. Back up that file privately to preserve the address. Tor guard state stays in the room directory, and the i2pd router stores state under `~/.i2pd/mogra-<room>`. SSH-profile users can still start the previous version's routes by passing a signed packet and holder keys explicitly. Its short aliases belong only to those profiles. [SSH profile guide](SSH-PROFILES.md)

</details>

[Native I2P streaming interface](https://i2p.net/en/docs/api/samv3/) · [Tor stream isolation](https://spec.torproject.org/socks-extensions.html)
