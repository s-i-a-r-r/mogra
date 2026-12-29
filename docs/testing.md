# MOGRA test results

**[Recorded baseline][run] · 42 distinct Python methods** · [Commit 86b7b61](https://github.com/s-i-a-r-r/mogra/commit/86b7b617f5ece141a4f6e853c57ee0f3fc145ab0)

[Individual tests](#individual-tests) · [Integration checks](#integration-checks) · [Package checks](#package-checks) · [Unverified areas](#unverified-areas)

| Target | Method results | Evidence |
| --- | ---: | --- |
| Linux loopback and disposable SSH relays | ✅ 42/42 | [Relay job][relay] |
| Linux with private Tor | ✅ 42/42 | [Same job, second run][relay] |
| Linux portable client | ✅ 6/6 | [Linux job][linux] |
| Windows portable client | ✅ 6/6 | [Windows job][win] |
| macOS portable client | ✅ 6/6 | [macOS job][mac] |
| [Android APK](android.md) | Emulator passed | [Android 15 job](https://github.com/s-i-a-r-r/mogra/actions/runs/52420536455/job/162155065952) |
| Physical ARM64 phone | 9/9 reported by maintainer | [Device results for 0.3.0](device-test.md) |
| Production APK | Signed and downloaded again, checksum matched | [Release run](https://github.com/s-i-a-r-r/mogra/actions/runs/52421702286) |
| Android / Termux | Untested | [Reproduction steps](apps.md#android-command-line) |

The six client methods are part of the 42. The rows below report Linux results. Script checks are listed separately. On each desktop the portable workflow also attempts installation, dependency checks, both help commands and an XSIAR module import. The desktop client tests use fixtures. The private Tor and I2P labs run on Linux. The Android tests use a loopback fixture.

**How to read the evidence.** A pass applies to the stated fixture and version. The [earlier Linux run](https://github.com/s-i-a-r-r/mogra/actions/runs/52165418703/attempts/1) timed out fetching an onion fixture. A repeat passed. The new fixture allows 25 seconds for each real Tor request within its bounded startup loop. The exact response is still required. A [later parallel run](https://github.com/s-i-a-r-r/mogra/actions/runs/52225321319/job/161500487850) also timed out. The workflow gives each Chutney bootstrap phase up to 210 seconds. This adjusts only the lab setup deadline. An independent [managed Tor test](../tests/router_recovery.py) forced the dedicated test process to exit in a disconnected namespace and observed another SOCKS handshake [after replacement][automatic]. Reliability remains under observation.

For live results open [GitHub Actions](https://github.com/s-i-a-r-r/mogra/actions/workflows/mogra.yml) and select a run. The Linux summary includes individual outcomes and integration tables. Empty suites and skipped tests fail the Linux suite step.

## Individual tests

[Browser](#browser) · [Privacy](#privacy) · [Native sites](#native-sites) · [IP links](#ip-links) · [Service](#service) · [Selected apps](#selected-apps) · [Portable client](#portable-client) · [Recovery](#managed-tor-recovery)

### Browser

[Source · test_browser.py](../tests/test_browser.py) · These six tests check launcher behavior and profile settings. See the [Firefox lab](#integration-checks) for runtime observations.

| # | Test | Expected behavior | Result |
| ---: | --- | --- | --- |
| 01 | `test_bad_display` | Reject an invalid Wayland display path. | ✅ Pass |
| 02 | `test_debian_launcher_dependency` | Expose the Debian `which` link when present, without mounting the whole alternatives directory. | ✅ Pass |
| 03 | `test_external_interface_refused` | Refuse a simulated namespace with an interface beyond loopback. | ✅ Pass |
| 04 | `test_missing_room_does_not_launch` | Start no browser when the room socket is missing. | ✅ Pass |
| 05 | `test_mounts` | Request a separate network and clean environment. Omit host home, resolver configuration and X11 mounts. | ✅ Pass |
| 06 | `test_profile` | Set SOCKS5, proxy DNS and Firefox fingerprinting controls. Disable WebRTC, WebGL, HTTP/3, prefetch and direct fallback. | ✅ Pass |

### Privacy

[Source · test_privacy.py](../tests/test_privacy.py) · Synthetic markers, simulated peers, temporary files and a loopback origin.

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

[Source · test_native.py](../tests/test_native.py) · Local TCP and XSIAR.

| # | Test | Expected behavior | Result |
| ---: | --- | --- | --- |
| 20 | `test_encrypted_exchange` | Exchange a 16,000-byte request, a 32,000-byte reply and an end marker. | ✅ Pass |
| 21 | `test_wrong_site_identity` | Reject a publisher whose identity differs from the requested pin. | ✅ Pass |
| 22 | `test_no_direct_fallback` | Return SOCKS failures for the tested invalid names, public HTTP and missing overlay socket. | ✅ Pass |

### IP links

[Source · test_iplink.py](../tests/test_iplink.py) · Synthetic packets over loopback. Real TUN devices are covered separately.

| # | Test | Expected behavior | Result |
| ---: | --- | --- | --- |
| 23 | `test_ipv4` | Preserve IPv4 packet bytes in both directions for TCP, UDP and ICMP protocol numbers. | ✅ Pass |
| 24 | `test_ipv6` | Preserve IPv6 packet bytes in both directions for TCP, UDP and ICMPv6 protocol numbers. | ✅ Pass |
| 25 | `test_unenrolled_identity` | Reject the wrong pinned peer. | ✅ Pass |
| 26 | `test_address_and_size_policy` | Reject empty, short, oversized and reversed packets. | ✅ Pass |
| 27 | `test_selected_exit_prefix` | Permit the chosen subnet only when the matching route and direction are configured. | ✅ Pass |

### Service

[Source · test_service.py](../tests/test_service.py) · The relay test contains several checks under a single method.

| # | Test | Expected behavior | Result |
| ---: | --- | --- | --- |
| 28 | `test_case_dot_and_v3_checksum` | Normalize case and trailing dots, resolve a signed alias, and reject bad checksums and unknown names. | ✅ Pass |
| 29 | `test_service` | Exercise signed profiles, relay pins, local origins, lifecycle, restart, identity checks and transport loss. | ✅ Pass |

### Selected apps

[Source · test_apps.py](../tests/test_apps.py) · Linux launcher and argument handling.

| # | Test | Expected behavior | Result |
| ---: | --- | --- | --- |
| 30 | `test_app_environment` | Remove inherited bypass settings and set both SOCKS proxy variables with remote DNS. | ✅ Pass |
| 31 | `test_exec_boundary` | Keep arguments separate. Request a clean namespace without the host resolver or home. | ✅ Pass |
| 32 | `test_refuse_external_path` | Reject missing programs, relative paths and executables outside /usr. | ✅ Pass |
| 33 | `test_no_room_no_launch` | Refuse to start the program if its room socket is absent. | ✅ Pass |

### Portable client

[Source · test_client.py](../tests/test_client.py) · Local test peers only.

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

## Integration checks

| Environment | What GitHub verified | Evidence |
| --- | --- | --- |
| Selected app | Isolated curl fetched the exact synthetic page by hostname with no external interface. | [✅ Browser job][browser] |
| SSH client | Verify host key and fetch the expected synthetic onion response via a forwarded room port. [Helper](../tests/forward_lab.py) | [✅ Relay job][relay] |
| Signed SSH profile | Reject modified profile data, a missing holder, a wrong host pin and a duplicate start. Stop after transport loss. | [✅ Relay job][relay] |
| Three SSH processes | Exchange a bidirectional IPv4 packet fixture over the authenticated IP link. [Helper](../tests/iplink_relays.py) | [✅ Relay job][relay] |
| Linux TUN · IPv4 | Ping the exit and routed subnet, fetch HTTP, echo UDP, disconnect and verify loss of subnet access and no default route. [Script](../tests/kernel_iplink.py) | [✅ Relay job][relay] |
| Linux TUN · IPv6 | Repeat with IPv6 addresses and an IPv6 route. | [✅ Relay job][relay] |
| Tor · signed profile | Fetch the private v3 origin by its onion name and a profile-scoped alias. | [✅ Tor job][relay] |
| Tor · automatic and portable | Fetch and compare an 80-byte page via a private Tor client. [Script](../tests/automatic_onion.py) | [✅ Tor job][relay] |
| Automatic room | Start, check status, replace a terminated Tor process, check the socket, stop and restart. | [✅ Automatic job][automatic] |
| Native .xsmog | Retrieve the expected 36 kB page through separate routers on an isolated seven-router I2P network. [Script](../tests/i2p_network.py) | [✅ Automatic job][automatic] |
| Browser network | Check loopback only, no host resolver path, and no external IPv4 or IPv6 TCP or UDP route on ports 53 and 443. [Script](../tests/browser_lab.py) | [✅ Browser job][browser] |
| Headless Firefox | Two launches sent the synthetic hostname through SOCKS. The page checked for a previous cookie, WebRTC, WebGL and a zero timezone offset. | [✅ Browser job][browser] |

**Why UDP appears twice.** Browser isolation blocks direct external UDP. The separate IP pilot deliberately carries UDP inside an enrolled route. Neither test measures unrelated device traffic.

Firefox logged graphics and nested sandbox warnings. The headless checks used an administrator-provisioned test namespace with a non-root browser identity. They do not establish desktop compatibility or prove that browser fingerprints are indistinguishable.

## Android checks

**[Recorded pass · 86b7b61](https://github.com/s-i-a-r-r/mogra/actions/runs/52420536455/job/162155065952)** · The table below describes the checks in that job. It includes four release policy tests, four unsigned package tests and a disposable signing setup test with GitHub writes mocked. It exercises the bridge, APK and synthetic Android clients separately from the Python service. The emulator uses a disposable signer. In the [separate release run](https://github.com/s-i-a-r-r/mogra/actions/runs/52421702286), the production certificate matched the expected fingerprint and the published file passed checksum verification.

**Download verifier** · [Five unit tests](../android/test/download.py) cover a matching fixture, altered checksums and filenames, signer mismatch or extra signers, wrong application metadata and SDK failure. The [build test](../android/test/release.sh) additionally runs Android SDK tools on a real disposable APK, first with its fixture pin and then with the production verifier, which must reject it. [See the latest run](https://github.com/s-i-a-r-r/mogra/actions/workflows/android.yml).

### Earlier timing failures

**[Earlier Android 15 x86-64 emulator pass](https://github.com/s-i-a-r-r/mogra/actions/runs/52271645592/job/161649857452)** · The separate manual SOCKS and three VPN scope checks below used synthetic traffic. A later runner failed to locate the first button after launching the app. The harness now waits for the activity before starting network deadlines. A [post-merge run](https://github.com/s-i-a-r-r/mogra/actions/runs/52273268786/job/161655230083) also encountered a missing UI dump during VPN activation. The harness retries a missing screen read without repeating a tap or relaxing network assertions.

[Android test workflow](https://github.com/s-i-a-r-r/mogra/actions/workflows/android.yml) · [Test program](../android/test/device.py) · [Install and debug](android.md)

### Recorded coverage

| Check | Required result |
| --- | --- |
| JVM | Two sessions get distinct credentials. The mock Tor endpoint receives a domain name. Plaintext fails on the public route. |
| Packaging | DEX defines the VPN adapter. APK signature and alignment verify. The unsigned package contains both 64-bit libraries and only expected files. |
| Signing input | A missing component, unexpected file, duplicate entry or invalid path fails inspection. Recheck the downloaded package and digest before accessing signing secrets. |
| Release policy | Refuse a wrong signer, missing key, pre-release version and absent or stale device approval. See [production checklist](production.md). |
| Manual SOCKS | The emulator accepts the session password, refuses incorrect credentials, UDP, literal IPs and port 80, and transfers the synthetic marker. |
| Upstream loss | The next request fails. Stop returns to idle. An unavailable port cannot start a new session. |
| Restart | The previous password fails on a restarted listener. The new password succeeds. |
| Permission denied | Cancel the VPN prompt, check for stopped state and watch the controlled room for an unexpected connection. |
| VPN routes | The test app sees default IPv4 and IPv6 routes and only the configured DNS server in each VPN scope. This inspects routing configuration, not packet delivery on both families. |
| One app | A separate test UID obtains a synthetic DNS mapping, opens TCP through the VPN and receives the mock room's reply. |
| Browser | A test HTTPS handler selected in the browser picker repeats the exchange. This does not exercise a full browser. |
| System-wide | The test UID repeats the exchange while Settings stands in for the excluded upstream app. This does not verify all system traffic. |

The first emulator run that reached VPN consent [caught a missing class](https://github.com/s-i-a-r-r/mogra/actions/runs/52270981639/job/161647652442). The build now includes the native adapter’s Java package and inspects class definitions before signing. The manual SOCKS test uses a six-byte TLS prefix. The new VPN fixtures require a full HTTPS exchange with a temporary certificate for marker.invalid, hostname checking and a known response. The temporary trust store belongs only to the test app. Android test results appear separately from the 42 Python methods.

## Package checks

**[0.3.0 package job · passed at 86b7b61](https://github.com/s-i-a-r-r/mogra/actions/runs/52420536412/job/162155066113)** · Two release-policy tests, wheel and source archive build, strict Twine checks, dependency check, installed manual and 42 installed tests outside the source directory. No upload was attempted in this verification job. The separate [publication workflow](https://github.com/s-i-a-r-r/mogra/actions/workflows/publish.yml) builds and validates the distributions and tests the installed wheel before a release.

### Historical package run · 0.3.0a3

| Step | Result for the recorded run |
| --- | --- |
| Match the requested version to project metadata | [✅ Passed][build] |
| Build wheel and source archive, run strict Twine checks on both | [✅ Passed][build] |
| Install the wheel, run pip dependency checks and verify the Unix manual | [✅ Passed][build] |
| Run the installed suite outside the source tree | [✅ 29/29 in the earlier build][build] |
| Store the distributions as GitHub Actions artifacts | [✅ Passed][build] |
| Publish on PyPI | [🔴 Upload blocked][publish] · No matching Trusted Publisher in this run |

Publishing is a separate operation. See [release workflow history](https://github.com/s-i-a-r-r/mogra/actions/workflows/publish.yml) for later attempts.

## Unverified areas

| Area | What remains open |
| --- | --- |
| Android | Independent review of the device observations and captures, other phone models, vendor background restrictions and longer sessions |
| Desktop and tracking | Graphical Wayland sessions, redirects, third-party resources and browser recognition across sites |
| Network | Packet captures at startup and shutdown, DNS outside the fixtures, real circuit reuse, public exits and timing correlation |
| Host and failure recovery | Other local users, crash dumps, sleep, network changes, sustained overload and an actual full disk |
| Deployment | Independent relay operators, Internet NAT, performance and an independent review of the protocol and artifacts |

## Reproduce a result

Use a disposable Linux host with the project installed. The full suite needs OpenSSH client and server, SSH agent support and curl. CI provisions the additional private networks, Firefox and TUN fixtures. The ordinary unittest command alone does not run the standalone labs.

| Scope | Command or workflow |
| --- | --- |
| Browser configuration | `python -m unittest discover -v -s tests -p test_browser.py` |
| Privacy regressions | `python -m unittest discover -v -s tests -p test_privacy.py` |
| All eight test modules | `python -m unittest discover -v -s tests` |
| Linux integrations | [Service workflow](../.github/workflows/mogra.yml) |
| Package verification without publishing | Use the **Verify distributions without publishing** job in the [service workflow](../.github/workflows/mogra.yml). |
| Download verifier, synthetic inputs | `python3 android/test/download.py -v` |
| Android metadata and input policy | `python3 android/test/policy.py -v` then `python3 android/test/package.py -v` |
| Backup and provisioning with mocked writes | `python3 android/test/setup.py -v` with JDK and Python 3.11+ |

[README](../README.md) · [Handbook](handbook.md) · [Original offline review](privacy-audit.md) · [Browser limits](browser.md#verification-and-limits)

[run]: https://github.com/s-i-a-r-r/mogra/actions/runs/52420536412
[relay]: https://github.com/s-i-a-r-r/mogra/actions/runs/52420536412/job/162155065718
[browser]: https://github.com/s-i-a-r-r/mogra/actions/runs/52420536412/job/162155066086
[automatic]: https://github.com/s-i-a-r-r/mogra/actions/runs/52420536412/job/162155066203
[linux]: https://github.com/s-i-a-r-r/mogra/actions/runs/52420536412/job/162155066132
[win]: https://github.com/s-i-a-r-r/mogra/actions/runs/52420536412/job/162155066095
[mac]: https://github.com/s-i-a-r-r/mogra/actions/runs/52420536412/job/162155065965
[build]: https://github.com/s-i-a-r-r/mogra/actions/runs/52164026677/job/161303365954
[publish]: https://github.com/s-i-a-r-r/mogra/actions/runs/52164026677/job/161303575744
