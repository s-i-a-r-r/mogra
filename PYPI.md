# MOGRA

MOGRA is a Linux networking service for browsing public HTTPS sites, visiting Tor onion services, and publishing XSIAR-authenticated .xsmog sites. Version 0.3.0a1 adds an experimental private IP link for enrolled operators.

![MOGRA routing for public HTTPS, onion, xsmog and selected IP packets](https://raw.githubusercontent.com/s-i-a-r-r/mogra/73db62d9d6961484b2c165ba68b8a7b388b85ee7/docs/assets/routes.svg)

## Start a browser connection

Install Tor and i2pd using your Linux package manager. With MOGRA installed in a Python 3.11+ environment, run the commands below as your normal user.

```sh
mogra service start
mogra status
curl --noproxy '' --proxy socks5h://127.0.0.1:17650 https://example.org/
mogra stop
```

For browsing, select SOCKS5 at 127.0.0.1, port 17650, and enable proxy hostname resolution. MOGRA starts a private Tor client for HTTPS and .onion traffic and an I2P router for native .xsmog sites. Your app's proxy settings determine which traffic follows these routes.

## Publish a private site

With the automatic room and a loopback HTTP server on port 8080 running, use `mogra publish --name portal --origin-port 8080`. Share its full printed .xsmog hostname. Each connection uses fresh XSIAR recipient and signing keys. The long-lived publisher identity lets visitors verify the site.

## Try an operator-run IP link

An enrolled client and exit can exchange IP packets using two Linux TUN interfaces and a signed three-relay SSH profile. The operator provides the hosts, known SSH keys, XSIAR identities and interface configuration. The IP pilot has a different privacy model from the browser's Tor and I2P routes. It has no public peer-discovery service or automatic device-wide DNS configuration.

See the [illustrated handbook](https://github.com/s-i-a-r-r/mogra/blob/pilot/private-ip-network/docs/handbook.md), [IP setup and troubleshooting](https://github.com/s-i-a-r-r/mogra/blob/pilot/private-ip-network/docs/ip-pilot.md) and [feature comparison](https://github.com/s-i-a-r-r/mogra/blob/pilot/private-ip-network/docs/network-comparison.md). For local help run `mogra --help` or `man mogra`. In a virtual environment, `man -l "$VIRTUAL_ENV/share/man/man1/mogra.1"` opens the installed page directly.
