# MOGRA service handbook

[MOGRA Pocket 0.3.0](https://github.com/s-i-a-r-r/mogra/releases/tag/v0.3.0) · XSIAR dependency 0.8.1 · [Offline privacy audit](privacy-audit.md)

[How routing works](#how-routing-works) · [Install and connect](#install-and-connect) · [Browse three kinds of site](#browse-three-kinds-of-site) · [Publish a native site](#publish-a-native-site) · [Keys and connections](#keys-and-connections) · [Rooms and stored identities](#rooms-and-stored-identities) · [Privacy boundaries](#privacy-boundaries) · [Troubleshoot a connection](#troubleshoot-a-connection) · [Commands and SSH profiles](#commands-and-ssh-profiles) · [Tests and source map](#tests-and-source-map)

## Choose a client

[Platform instructions and debugging](apps.md) · [Test results](testing.md)

| Need | Start here |
| --- | --- |
| Local Tor and optional I2P | `mogra-client --tor-port 9050` with optional `--sam-port 7656` |
| Private Linux host | `mogra-client --ssh user@host` with an independently verified host key |
| Selected Linux process | `mogra app -- curl --fail https://example.org/` |
| Android phone | [Pocket routing and coverage](android.md) · [Verify the APK](android.md#verify-a-release-download) |
| Listener diagnostic | `mogra doctor` or `mogra-client --check` |

## Isolated Firefox

![Browser isolation](assets/browser.svg)

Use [mogra browser](browser.md) for a disposable Firefox session in a loopback-only namespace. Ordinary SOCKS apps keep their existing network access.

## How routing works

![Tor for HTTPS and onion, I2P and XSIAR for native sites](assets/routes.svg)

MOGRA is a Linux service you run on your own computer. Point a compatible browser or app at its local SOCKS5 proxy. The address you enter tells MOGRA which network to use. The XSIAR library is installed as a dependency and runs inside MOGRA.

### Three examples

| What you open | What happens |
| --- | --- |
| A newspaper's regular HTTPS URL | Tor carries the connection to an exit. Your browser checks the newspaper's TLS certificate. The newspaper sees the exit's IP. |
| The newspaper's v3 .onion URL | Tor connects to its onion service within the network. An onion publisher supplies this address. |
| The newspaper's native .xsmog URL | I2P carries the connection to its MOGRA publisher. The visitor's MOGRA checks the site's XSIAR key against the address. |

A conventional VPN sends selected traffic through a VPN provider. MOGRA takes TCP connections from apps configured to use its proxy. A publisher must set up a native site before it can share a .xsmog address. Adding the suffix to an existing .com name cannot create that site.

## Install and connect

Use a Linux machine with Python 3.11 or newer. These commands assume Debian or Ubuntu, a shell with sudo access for system packages, and a fresh checkout. Run MOGRA itself as your normal user.

### 1. Install the service

```sh
sudo apt-get update
sudo apt-get install git curl tor i2pd python3-venv
python3 --version
# Start in the extracted source root containing pyproject.toml
python3 -m venv .venv
. .venv/bin/activate
python -m pip install .
python -m pip show mogra-service xsiar
```

Install from the supplied copy to include the local changes. These installation steps can access package repositories. The worker uses the interpreter's installed packages and drops PYTHONPATH. Each new terminal that uses the CLI needs the virtual environment activated.

### 2. Start a room and make a request

![App configuration including SOCKS5 and proxy DNS](assets/settings.svg)

```sh
mogra service start
mogra status
curl --noproxy '' --proxy socks5h://127.0.0.1:17650 https://example.org/
```

Expected status begins with `Running at socks5h://127.0.0.1:17650`. This confirms the local listener is ready. The first request can take several minutes while routes form. Receiving the example page checks a public HTTPS destination end to end.

### 3. Connect a browser

In the browser's manual proxy settings, set the SOCKS host to `127.0.0.1`, port `17650`, and version to SOCKS5. Enable hostname resolution through SOCKS5. Use a separate browser profile if you want a separate cookie history. To end the session, run `mogra stop`; restore the browser's previous proxy setting when you want ordinary browsing again.

## Browse three kinds of site

Keep the default room running. Define the proxy in each shell where you run the following examples. In curl, `socks5h` asks the proxy to handle the hostname. An empty `--noproxy` overrides any proxy-bypass list for this request.

```sh
proxy=socks5h://127.0.0.1:17650
```

### Public HTTPS

```sh
curl --noproxy '' --proxy "$proxy" https://example.org/
```

Expected result: the site's HTML. Automatic mode accepts public traffic on port 443 and checks for the start of a TLS handshake. Keep certificate verification enabled.

### A v3 onion service

Obtain the full URL and its scheme from the publisher through a trusted channel. Paste it at the prompt. The onion service label has 56 characters before .onion; copying the full URL preserves any path or port.

```sh
read -r -p 'Publisher onion URL: ' onion_url
curl --noproxy '' --proxy "$proxy" "$onion_url"
```

Expected result: the publisher's page. A v3 address with an invalid checksum is rejected. An offline onion service may have a valid address and still fail to load.

### A native .xsmog service

Use the hostname printed by a running MOGRA publisher. This example assumes the publisher serves HTTP on site port 80, as in the next walkthrough. Paste just the hostname when prompted.

```sh
read -r -p 'Published .xsmog hostname: ' site
curl --noproxy '' --proxy "$proxy" "http://$site/"
```

The first 52-character label identifies the site's XSIAR verification key. The second identifies its I2P destination. Both travel together in the address. Use the full address even when the publisher calls the site by a short local name.

## Publish a native site

This example serves a page containing **Hello from MOGRA**. Use two terminals on the publisher machine and a third on a visitor machine. The visitor needs a running MOGRA room and the published hostname.

### Terminal A · start a loopback origin

```sh
. .venv/bin/activate
python -m mogra.demo_origin
```

The demo returns one fixed page on loopback. It omits access logs and software banners and serves no files. Run it only for this example. Your own application can still reveal hostnames, cookies, paths and versions. Review its logs, redirects and error pages before publishing.

### Terminal B · verify the origin and publish

From the repository directory, activate the environment. Start the default room if it is stopped. The first curl checks the local application before adding any network layers.

```sh
. .venv/bin/activate
curl --noproxy '*' http://127.0.0.1:8080/
mogra status
mogra publish --name portal --origin-port 8080
```

The publisher prints `MOGRA site …xsmog on port 80`. Copy the hostname only and keep both terminals running. Here, 8080 is the private application port and 80 is the port the visitor addresses. The label `portal` selects a local identity file.

### Terminal C · visit and verify

```sh
read -r -p 'Published .xsmog hostname: ' site
curl --noproxy '' --proxy socks5h://127.0.0.1:17650 "http://$site/"
```

Expected response: **Hello from MOGRA**. On the publisher, Ctrl-C stops the publisher or the demo origin in its respective terminal. Run `mogra stop` to stop the room. To publish the same address later, use the same room, site name and identity file. For HTTPS, serve TLS at the origin, set `--site-port 443` and use a certificate the visitor trusts for the full hostname.

## Keys and connections

![Publisher identity and six fresh pairs per connection](assets/keys.svg)

For each successful native connection, MOGRA creates **four fresh XSIAR recipient key pairs and two fresh signing key pairs**. This counts the pairs created when the visitor and publisher each build a channel. A browser can open several connections while loading one page.

| Generated or retained | Visitor | Publisher | Purpose |
| --- | --- | --- | --- |
| Fresh recipient pairs | 2 | 2 | The sender encrypts to both recipient keys at the other end. Both private keys belong to that receiving endpoint. |
| Fresh signing pairs | 1 | 1 | Each side signs its outgoing records; the peer verifies them. |
| Persistent site signer | 0 | 1 reused | Authenticates the publisher's handshake and keeps its site identity stable. |

### How the visitor knows which site answered

```mermaid
sequenceDiagram
    participant V as Visitor MOGRA
    participant P as Publisher MOGRA
    V->>P: Public channel keys and requested port
    P->>V: Public channel keys and signed handshake
    V->>V: Check site fingerprint and signature
    V->>P: Encrypted OPEN
    P->>V: Encrypted READY after origin connects
    V->>P: Signed, encrypted request records
    P->>V: Signed, encrypted response records
```

The signed handshake covers the requested hostname, port and both sets of channel data. Each record is tied to this handshake, its direction and sequence number. MOGRA reads application data in chunks of up to 32 KiB and authenticates the end of each direction. XSIAR handles record encryption; I2P handles the multi-hop route. The six-pair count excludes the persistent signer, record-level key material and router-managed keys.

## Rooms and stored identities

A room has a local proxy port, its own router processes and persistent state. Run the commands below alongside the default room to open a second one. Select the second port in the app that should use it.

```sh
mogra start --room work --listen-port 17651
mogra status --room work
curl --noproxy '' --proxy socks5h://127.0.0.1:17651 https://example.org/
mogra stop --room work
```

Use a distinct port for each running room. Room names and local site names use one to 24 lowercase letters, digits or hyphens and start with a letter or digit. To publish in a particular room, add `--room work` to the publish command while that room is running.

### Where to look

| Location | Contents and handling |
| --- | --- |
| `/tmp/mogra-<uid>/<room>/` | Per-user runtime control socket, lock and temporary worker files. The owner and mode are checked. |
| `$XDG_STATE_HOME/mogra/<room>/` | Persistent room data. With the default environment, use `~/.local/state/mogra/<room>/`. The tor subdirectory contains Tor state. |
| `<room>/<site-name>.json` inside the MOGRA state directory | Private publisher identity, I2P destination and local unlocking material. The file is restricted to its owner. |
| `~/.i2pd/mogra-<room>/` | Persistent state and managed configuration of the room's I2P router. |

### Preserve a published address

Stop the publisher before copying its identity into your encrypted backup. Treat that file like the private key to the site. To restore, stop the publisher, place the saved file under the same room and site name, use a user-owned private directory (0700) and an owner-only file (0600), then republish. Compare the printed address with the one you shared. Losing the identity requires distributing a new address. If the file was exposed, use a new identity and communicate its address through a trusted channel.

## Privacy boundaries

![Visible and uncovered traffic](assets/coverage.svg)

Decide what needs protection before using MOGRA. Keeping a site's location private, encrypting its content in transit and keeping a person's identity private are different goals.

| Who or what | What they can observe |
| --- | --- |
| Browser and visited site | The browser has the content it displays. The site receives your requests, cookies and account details you send. Logging in can identify you. |
| Public HTTPS exit | A Tor exit can observe the destination and traffic timing. Browser-verified HTTPS protects the web content in transit to the destination. |
| Native publisher | I2P carries the stream. The publisher's MOGRA verifies and decrypts its records, then passes application bytes to the local origin. |
| Local machine | Other local processes can reach the loopback proxy. The publishing account can read its identity file for unattended startup. Use a trusted machine. |
| Traffic outside the proxy | Only compatible applications' proxied TCP connections are covered. Independent DNS, UDP, WebRTC and browser bypass settings require separate consideration. |

### What the tests establish

The repository shows functional tests for routing, encryption, publisher identity checks and failure handling. Live deployments have different peers, timing and users. The project documents its native transport as experimental and unaudited. Key counts and hop settings alone cannot establish comparative anonymity.

### Practical example

Two browser profiles can use different MOGRA rooms and ports. If both sign in to the same account, the website can associate both sessions with that account. The room boundary separates routing state; browser and account choices still matter.

## Troubleshoot a connection

Start at the local listener and move outward. Change one thing at a time. An unavailable upstream can produce a generic SOCKS error in curl because the proxy does not expose every internal exception.

| Symptom | What to check next |
| --- | --- |
| Shell cannot find mogra, tor or i2pd | Activate the project's virtual environment. Check the installed packages and engine binaries using the commands below. |
| Stopped or connection refused | Run status for the same room the app uses. Start that room if needed and match the app port to its reported port. |
| Room already running, or address in use | Reuse the running room. For a second room, choose a distinct name and a free port. Inspect local listeners before stopping anything. |
| Running, but a regular site fails | Try the public HTTPS example. Confirm SOCKS5 with proxy DNS, port 443, normal certificate checks and time for Tor bootstrap. |
| .onion fails while regular HTTPS works | Check the entire v3 address, URL scheme and port against the publisher's copy. A successful public request only tests the exit route. |
| .xsmog fails while .onion works | Check the complete two-label hostname, active publisher and site port. On the publisher, fetch its loopback origin. Give I2P time to form tunnels. |
| Unsafe runtime directory or identity error | Check the owner's UID and directory permissions. Keep the original identity safe. A mismatched hostname must be obtained again from the publisher. |

### Read-only checks on the local machine

```sh
python -m pip show mogra-service xsiar
command -v tor i2pd
mogra status
ss -ltn
ls -ld "/tmp/mogra-$(id -u)" "/tmp/mogra-$(id -u)/default"
```

Use `curl --verbose` with the proxy in a disposable example request to inspect connection and TLS stages. Redact hostnames, addresses, cookies, authorization headers and local paths before sharing output. Keep identity JSON and private keys out of bug reports.

## Commands and SSH profiles

| Command | Purpose |
| --- | --- |
| `mogra start` or `mogra service start` | Start automatic mode. Defaults are room default and loopback port 17650. |
| `mogra start --room NAME --listen-port PORT` | Start another automatic room with its own listener. |
| `mogra status [--room NAME]` | Print local status. A stopped room gives exit code 1 for status. |
| `mogra stop [--room NAME]` | Stop a room. Returns Stopped if it was already stopped. |
| `mogra publish --origin-port PORT` | Run a foreground publisher. Options include --name (default site), --site-port (80), and --room (default). |
| `mogra check-profile FILE` | Validate the structure of an unsealed SSH route JSON. Successful output is Profile format valid. |

### Existing signed SSH profiles

A signed profile selects three operator-supplied SSH relays. Ordinary web connections leave through the third relay. Onion traffic uses the Tor service at the exit. A short .xsmog alias in this mode maps to an onion address inside the signed profile. An automatic-mode native address instead identifies an I2P destination and XSIAR signer.

For an existing profile named route.xs3 with two holders, load the three SSH client identities into your agent, then run the example below with your actual signer and holder paths. The listening port comes from the signed profile. The XSIAR room context must match the room name.

```sh
mogra check-profile route.json
mogra start route.xs3 --trust owner --key alice --key bob
mogra status
mogra stop
```

`--key` is repeatable. Profile mode also accepts `--passphrase-file` and `--factor-file` when required by the holder keys. Keep these files private. For the JSON schema, relay setup, public-key pinning, profile sealing and alias registration, see the [SSH profile guide](../SSH-PROFILES.md). Run `mogra start --help` or `mogra publish --help` to inspect the installed CLI.

## Tests and source map

### Reproduce the native channel checks

From the repository root with the environment activated, run the focused suite. It needs local loopback TCP and uses disposable keys. The expected result is three passing tests.

```sh
python -m unittest discover -v -s tests -p test_native.py
```

To run the broader suite, use `python -m unittest discover -v -s tests`. The relay integration requires Linux, OpenSSH client and server, an SSH agent and curl. The workflow prepares those prerequisites and runs the additional Tor and I2P network fixtures.

### Release evidence

| Question | Open |
| --- | --- |
| Which checks passed in the recorded build? | [42 individual results](testing.md#individual-tests) |
| Which checks used real routers or TUN devices? | [Integration checks](testing.md#integration-checks) |
| Did the wheel pass its checks? | [Package checks](testing.md#package-checks) |
| What still needs verification? | [Coverage gaps](testing.md#unverified-areas) |

### Where the behavior lives

[CLI and arguments](../mogra/__main__.py) · [Room lifecycle](../mogra/daemon.py) · [Router startup](../mogra/automatic.py) · [SOCKS routing](../mogra/proxy.py) · [I2P interface](../mogra/sam.py) · [Publisher identity](../mogra/site.py) · [XSIAR handshake and records](../mogra/native.py) · [CI workflow](../.github/workflows/mogra.yml)

[Verified baseline CI run](https://github.com/s-i-a-r-r/mogra/actions/runs/52340636930) · [MOGRA repository](https://github.com/s-i-a-r-r/mogra) · [XSIAR library](https://github.com/s-i-a-r-r/xsiar) · [Tor onion services](https://community.torproject.org/onion-services/overview/) · [I2P SAM protocol](https://i2p.net/en/docs/api/samv3/)

## Managed Tor recovery

[Follow the troubleshooting diagram](apps.md#when-tor-stops-intermittently)

A running automatic room keeps its SOCKS listener bound when its Tor child exits. New Tor requests can fail until a replacement is ready. Existing streams are lost and MOGRA never replays them. Native I2P requests use a separate path. Run `mogra status` to see whether the socket is being restored. A listening socket does not prove circuit readiness.

The delays are 1, 3 and 9 seconds, with three replacements per room lifetime. An explicit stop cancels recovery. Failed process creation, exhausted retries, i2pd exit or loss of a signed profile's SSH transport closes the room. Close client applications before stopping, then use `mogra start` and `mogra doctor` after fixing the upstream. The [Android client](android.md) cannot restart a separate Android Tor provider or SSH app.
