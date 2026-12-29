![MOGRA · Route selected apps through Tor and I2P](docs/assets/mogra-banner.svg)

**0.3.0 · Release target**　[Production checklist](docs/production.md)　[Install](#quick-start) · [Choose apps](#choose-your-apps) · [Platforms](#platforms) · [Tests](#test-results) · [Debug](#debug-a-connection) · [Publish a site](#publish-a-site)

MOGRA gives selected apps one local SOCKS5 address. It routes ordinary HTTPS and onion services through Tor. Native `.xsmog` sites use I2P and XSIAR. You can use your own routers, run a managed Linux room or reach that room over SSH.

![App selection, local routers, private SSH host and destinations](docs/assets/apps.svg)

## Android · MOGRA Pocket

[Stable releases](https://github.com/s-i-a-r-r/mogra/releases) · [Setup and troubleshooting](docs/android.md) · [Test evidence](docs/testing.md)

![Choose coverage, a route and destinations](docs/assets/pocket.svg)

**Pocket 0.3.0 is awaiting a physical Android test.** The permanent signing identity is configured. There is no approved 0.3.0 APK yet. The Python service ships separately.

| Stage | Status | Evidence or next action |
| --- | --- | --- |
| Build and emulator | Passed at `8a5d4ca` | [Android 15, x86-64 · both ABIs packaged](https://github.com/s-i-a-r-r/mogra/actions/runs/52340637041/job/161882778706) |
| Signing setup | Configured | [Public certificate and verification steps](docs/android.md#verify-a-release-download) |
| Physical ARM64 | **Untested** | [Nine checks on a dedicated phone](docs/device-test.md) |
| Production APK | Pending review | [Release procedure](docs/production.md) · [GitHub releases](https://github.com/s-i-a-r-r/mogra/releases) |

Do not install an unsigned Actions artifact or an earlier test APK. They cannot establish the production signer's identity.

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
| Start fresh in Firefox | [`mogra browser`](#isolated-firefox) | Temporary profile, isolated network and restrictive preferences on compatible Linux desktops. |
| Use several existing apps | [Set SOCKS5 and proxy DNS in each](#other-apps) | Only requests that use the proxy follow MOGRA. |
| Separate work and personal sessions | [Two rooms](#other-apps) | Independent router processes and state on Linux. Use separate app profiles as well. |
| Use another device | [`mogra-client --ssh user@host`](docs/apps.md#private-linux-host) | Encrypted transport to your own Linux host. That host sees your client IP and destinations. |
| Host a private site | [`mogra publish`](#publish-a-site) | A reusable address tied to the site's signing identity. |
| Route selected IP subnets | [Linux IP pilot](#optional-ip-pilot) | Two enrolled endpoints, three operator-supplied relays and explicit routes. |

**Coverage depends on the client.** Desktop SOCKS settings affect participating apps. Android VPN modes request routes for the chosen scope. There is no persistent kill switch. Accounts, cookies, timing and browser characteristics can identify you.

## Platforms

| Platform | What runs here | Evidence at `8a5d4ca` |
| --- | --- | --- |
| Linux | Managed service, client, isolated apps, Firefox, publisher and IP pilot | [42/42 and private network labs](docs/testing.md) |
| Windows | Python client with local routers or OpenSSH | [6/6 client checks and install](https://github.com/s-i-a-r-r/mogra/actions/runs/52340636930/job/161882779560) |
| macOS | Python client with local routers or OpenSSH | [6/6 client checks and install](https://github.com/s-i-a-r-r/mogra/actions/runs/52340636930/job/161882779048) |
| Android | [Pocket APK](docs/android.md) and [experimental Termux command line](docs/apps.md#android-command-line) | [Coverage limits](docs/android.md) · [Android 15 emulator passed](https://github.com/s-i-a-r-r/mogra/actions/runs/52340637041/job/161882778706) · Physical phones untested. |

The desktop client jobs use local test peers. Live private Tor, SSH, I2P and headless browser isolation are tested on Linux only. [Platform setup and limitations](docs/apps.md)

## How it works

![Public HTTPS uses a Tor exit. Onion services use Tor rendezvous. Native .xsmog sites use I2P and XSIAR. The separate Linux IP pilot uses three SSH relays.](docs/assets/routes.svg)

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
| Lokinet comparison | [Feature matrix](docs/network-comparison.md) | Compares IP routes, exits, names and deployment. No interoperability or performance ranking was tested. |

## Quick start

**1 · Install** on Debian or Ubuntu from this source directory with Python 3.11+. [Windows, macOS and Android instructions](docs/apps.md#platform-setup)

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

Choose one listener per port. Replace example router ports with your actual settings. Use a dedicated local Tor SOCKS listener with `IsolateSOCKSAuth`. Foreground clients stop with Ctrl+C. [Examples, including SSH and Wayland](docs/apps.md)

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

Select **SOCKS5 → 127.0.0.1 → 17650 → proxy DNS**. Apply this separately to each app. Disable proxy bypasses. The app can still use the device network independently.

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

<details>
<summary><strong>Expand the 42 individual tests and outcomes</strong></summary>

### Browser

| # | Test | Expected behavior | Result |
| ---: | --- | --- | --- |
| 01 | `test_bad_display` | Reject an invalid Wayland display path. | ✅ Pass |
| 02 | `test_debian_launcher_dependency` | Expose the Debian `which` link when present, without mounting the whole alternatives directory. | ✅ Pass |
| 03 | `test_external_interface_refused` | Refuse a simulated namespace with an interface beyond loopback. | ✅ Pass |
| 04 | `test_missing_room_does_not_launch` | Start no browser when the room socket is missing. | ✅ Pass |
| 05 | `test_mounts` | Request a separate network and clean environment. Omit host home, resolver configuration and X11 mounts. | ✅ Pass |
| 06 | `test_profile` | Set SOCKS5, proxy DNS and Firefox fingerprinting controls. Disable WebRTC, WebGL, HTTP/3, prefetch and direct fallback. | ✅ Pass |

### Privacy

| # | Test | Expected behavior | Result |
| ---: | --- | --- | --- |
| 07 | `test_routes` | Send domain, IPv4 and IPv6 requests to the mock Tor socket. Reject UDP and upstream refusal without a direct dial or resolver call. | ✅ Pass |
| 08 | `test_scope` | Repeat the credential for identical inputs and change it for another room token or site. | ✅ Pass |
| 09 | `test_sam` | Request transient I2P sessions with different IDs on loopback. Reject SAM 3.0. | ✅ Pass |
| 10 | `test_record_delivery` | Observe four distinct recipient keys. Deliver one valid record and reject reordered, repeated, short and empty records. | ✅ Pass |
| 11 | `test_metadata_visibility` | Preserve the TLS name and copied application headers at expected boundaries. Refuse plain HTTP bytes on the public TLS path. | ✅ Pass |
| 12 | `test_router_startup` | Clean up both failed router launches, omit the marker from diagnostics and child environments, and bind SAM to loopback. | ✅ Pass |
| 13 | `test_pilot_env` | Exclude an unrelated parent variable from pilot SSH startup. | ✅ Pass |
| 14 | `test_router_exit_and_capacity` | Accept 32 simulated clients, close the excess connection, request a 0600 browser socket and close listeners on child exit. | ✅ Pass |
| 15 | `test_concurrent_start` | Reject a second start while the room lock is held. | ✅ Pass |
| 16 | `test_worker_env` | Exclude an unrelated parent variable from worker startup. | ✅ Pass |
| 17 | `test_file_error` | Return an error for a missing profile without displaying its marked filename. | ✅ Pass |
| 18 | `test_private_write` | Leave no partial file after simulated disk exhaustion and create the successful file with mode 0600. | ✅ Pass |
| 19 | `test_handbook_origin` | Return the fixed demo page without a server banner, logged query marker or reflected host and address. | ✅ Pass |

### Native sites

| # | Test | Expected behavior | Result |
| ---: | --- | --- | --- |
| 20 | `test_encrypted_exchange` | Exchange a 16,000-byte request, a 32,000-byte reply and an end marker. | ✅ Pass |
| 21 | `test_wrong_site_identity` | Reject a publisher whose identity differs from the requested pin. | ✅ Pass |
| 22 | `test_no_direct_fallback` | Return SOCKS failures for the tested invalid names, public HTTP and missing overlay socket. | ✅ Pass |

### IP links

| # | Test | Expected behavior | Result |
| ---: | --- | --- | --- |
| 23 | `test_ipv4` | Preserve IPv4 packet bytes in both directions for TCP, UDP and ICMP protocol numbers. | ✅ Pass |
| 24 | `test_ipv6` | Preserve IPv6 packet bytes in both directions for TCP, UDP and ICMPv6 protocol numbers. | ✅ Pass |
| 25 | `test_unenrolled_identity` | Reject the wrong pinned peer. | ✅ Pass |
| 26 | `test_address_and_size_policy` | Reject empty, short, oversized and reversed packets. | ✅ Pass |
| 27 | `test_selected_exit_prefix` | Permit the chosen subnet only when the matching route and direction are configured. | ✅ Pass |

### Service

| # | Test | Expected behavior | Result |
| ---: | --- | --- | --- |
| 28 | `test_case_dot_and_v3_checksum` | Normalize case and trailing dots, resolve a signed alias, and reject bad checksums and unknown names. | ✅ Pass |
| 29 | `test_service` | Exercise signed profiles, relay pins, local origins, lifecycle, restart, identity checks and transport loss. | ✅ Pass |

### Selected apps

| # | Test | Expected behavior | Result |
| ---: | --- | --- | --- |
| 30 | `test_app_environment` | Remove inherited bypass settings and set both SOCKS proxy variables with remote DNS. | ✅ Pass |
| 31 | `test_exec_boundary` | Keep arguments separate. Request a clean namespace without the host resolver or home. | ✅ Pass |
| 32 | `test_refuse_external_path` | Reject missing programs, relative paths and executables outside /usr. | ✅ Pass |
| 33 | `test_no_room_no_launch` | Refuse to start the program if its room socket is absent. | ✅ Pass |

### Portable client

| # | Test | Expected behavior | Result |
| ---: | --- | --- | --- |
| 34 | `test_port_policy` | Reject port collisions and ports outside the valid range. | ✅ Pass |
| 35 | `test_forward_command` | Require strict SSH host keys and loopback binding. Reject unsafe hosts and ports. | ✅ Pass |
| 36 | `test_hostname_and_scope` | Pass the hostname through SOCKS without a resolver call. Distinguish destination credentials. | ✅ Pass |
| 37 | `test_refusals` | Reject UDP, public port 80 and native requests without SAM. Stop plaintext on 443. | ✅ Pass |
| 38 | `test_router_loss` | Return a failure when the local Tor listener disappears. | ✅ Pass |
| 39 | `test_doctor` | Accept a valid SOCKS greeting without opening a route and reject the wrong reply. | ✅ Pass |

### Managed Tor recovery

| # | Test | Expected behavior | Result |
| --- | --- | --- | --- |
| 40 | `test_bounded_recovery` | Stop after exhausting the restart budget. | ✅ Pass |
| 41 | `test_stop_during_backoff` | Cancel a delayed restart immediately on stop. | ✅ Pass |
| 42 | `test_stop_during_spawn` | Collect a replacement created while shutdown is in progress. | ✅ Pass |

</details>

### Android and distribution checks

| Check | Result at `8a5d4ca` | Boundary |
| --- | --- | --- |
| [Manual SOCKS5](https://github.com/s-i-a-r-r/mogra/actions/runs/52340637041/job/161882778706) | Passed login, wrong password, restart and loss of upstream | Local test service |
| [Browser, one app, system](https://github.com/s-i-a-r-r/mogra/actions/runs/52340637041/job/161882778706) | Passed VPN denial, route inspection, mapped DNS and certificate-checked HTTPS | Android 15 emulator, synthetic apps |
| [Python distributions](https://github.com/s-i-a-r-r/mogra/actions/runs/52340636930/job/161882779176) | Wheel and source archive passed strict checks. Installed wheel passed 42 tests. | No upload in this job |
| [Phone and network changes](docs/device-test.md) | Untested | Physical ARM64 approval required |

[Android cases](docs/testing.md#android-checks) · [Reproduce tests](docs/testing.md#reproduce-a-result) · [Release status](docs/production.md)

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

[Evidence and reproduction](docs/testing.md) · [Package checks](docs/testing.md#package-checks) · [Open risks](docs/testing.md#unverified-areas)

An earlier Tor fixture timed out and passed on rerun. Graphical Wayland sessions, real-device packet captures, complete fingerprint resistance and public-network performance remain unverified. These checks do not establish anonymity.

## Ordinary proxy boundaries

![Only configured SOCKS TCP and proxy-resolved names follow these routes. Other apps, UDP, local DNS, logins and cookies remain outside proxy control.](docs/assets/coverage.svg)

Use a trusted single-user host. Local programs can reach SOCKS and SAM. Keep HTTPS certificate checks enabled. **No live packet capture was performed in the offline review.**

## Debug a connection

**Tor stopped?** [Follow the recovery diagram](docs/apps.md#when-tor-stops-intermittently) · [Android troubleshooting](docs/android.md#3--diagnose) · [Check a downloaded APK](docs/android.md#verify-a-release-download)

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

[Step-by-step diagnosis](docs/apps.md#diagnose) · [Service handbook](docs/handbook.md) · [Manual](man/mogra.1) · [Audit results](docs/privacy-audit.md) · [Test plan](docs/privacy-audit-plan.md) · [Changes](CHANGELOG.md)

## Optional IP pilot

Two enrolled Linux endpoints exchange selected IP packets over three operator-managed SSH relays. XSIAR authenticates the endpoints. Operators supply the relays, TUN devices and routes. Device-wide DNS and a kill switch are outside this pilot.

[Operator guide](docs/ip-pilot.md) · [Signed SSH profiles](SSH-PROFILES.md) · [Feature comparison](docs/network-comparison.md) · [XSIAR](https://github.com/s-i-a-r-r/xsiar)
