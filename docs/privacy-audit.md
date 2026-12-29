# MOGRA • Offline privacy audit

**0.3.0a1 development snapshot · 28 December 2026 · historical offline results**

22 tests passed. One integration test failed during SSH agent setup. Four exposure categories were addressed in this copy. No packets were captured. The evidence comes from in-memory streams, mock launch arguments, filesystem checks and our own loopback endpoints.

See [subsequent test results](testing.md) for later Linux integrations, including the SSH check that was blocked here.

The fixes are included in 0.3.0a2. The release also pins setuptools to 84.2.1 and removes external website tests. The table below records the original review.

[Plan and criteria](privacy-audit-plan.md) · [Regression tests](../tests/test_privacy.py) · [Operator handbook](handbook.md)

## What each observer sees

```mermaid
flowchart TD
    A["Application"] -->|SOCKS CONNECT| B["Loopback proxy"]
    A -. "Bypass or independent DNS" .-> X["Outside proxy coverage"]
    B -->|Public HTTPS| T["Tor socket sees destination and TLS hello"]
    B -->|Onion| R["Tor onion route"]
    B -->|Native site| I["SAM session and XSIAR channel"]
    I --> P["Publisher reads application data"]
    P --> O["Origin can log headers and paths"]
    T -. "Live path untested" .-> W["Website sees application identity"]
```

The diagram shows intended routes. The proxy checked a six-byte TLS prefix on the public route. Certificate checks remain the client's responsibility. In the memory fixture the entire ClientHello including orchid.invalid reached the mock Tor peer unchanged. A separate byte-copy fixture retained the cookie and User-Agent. These are expected visibility boundaries. They do not establish what any remote observer received.

## Results

Leak refers to the baseline. The last column covers the modified copy. Severity estimates the consequence if another process, log reader or visitor obtains the information. Medium covers potentially sensitive environment values or request data. Low covers local diagnostic detail or a software banner. A dash means no confirmed exposure to rate.

| Area | Test | Result | Severity | Fix or limit |
|---|---|---|---|---|
| Network | Domain, IPv4, IPv6, UDP and refused Tor socket | no leak observed | — | Only the mocked Tor socket was requested. UDP refused. |
| Network | OS DNS, bypass, startup and shutdown packets | untested | — | No packet capture or live overlays. |
| Isolation | Two token inputs, two sites and two SAM sessions | no leak observed | — | Same site and token repeat. Changed inputs differ. SAM requested transient IDs. |
| Isolation | Live circuits, destination and key reuse after restart | untested | — | Persistent publisher identity is intentional. |
| Protocol | XSIAR exchange, wrong pin, duplicate, out-of-order, short and zero-length records, SAM 3.0 | no leak observed | — | Invalid fixtures did not deliver data. Local XSIAR source only. |
| Protocol | Broader malformed input and native downgrade | untested | — | No exhaustive compatibility testing. |
| Metadata | SNI, size, cookie and agent in controlled streams | no leak observed | — | Visible at expected boundaries. No metadata removal. |
| Metadata | Timing, browser, redirects and third parties | untested | — | No browser session or wire trace. |
| Local | Parent environment inherited by four child roles | leak | Medium | Explicit environments for worker, Tor, i2pd and pilot SSH. |
| Local | Router stderr and CLI file path | leak | Low | Report process exit or OS error number. |
| Local | State directory and private file modes | no leak observed | — | Sample directory private. New file mode 0600. |
| Local | Other users, process listing, dumps and system logs | untested | — | Trust the local account. Loopback is shared. |
| Publisher | Example logs request path and client address | leak | Medium | Fixed-page example omits request logs. |
| Publisher | Example emits server and runtime versions | leak | Low | Omit Server header and file serving. |
| Publisher | Deployed origin IP, hostname and error pages | untested | — | Only the sample GET was exercised. |
| Failures | Simulated exit, capacity, lock and disk write failure | no leak observed | — | Listeners closed, excess client refused, no partial file. |
| Failures | Real crashes, link changes, sleep, full disk and load | untested | — | SSH integration blocked before route setup. |
| Supply chain | Local wheel build, install and metadata | no leak observed | — | Offline install with dependencies disabled. |
| Supply chain | Artifact provenance and dependency integrity | untested | — | XSIAR version pinned. Build backend uses a range. |
| Code and docs | Compare guide, examples and routing source | no leak observed | — | Corrected SSH-only descriptions and separated historical CI. Live coverage remains open. |

## Before and after

```mermaid
flowchart LR
    C["Parent values"] --> E["Explicit environment"]
    E --> U["Worker"]
    E --> S["Pilot SSH"]
    U --> F["Router environment"]
    F --> T["Tor and i2pd"]
    T --> D["Discard raw output"]
    T --> R["Name and exit code"]
```

- **Child processes.** The fake variable FAKE-ORCHID-31 appeared in the effective environment for both router launches. Worker and pilot SSH had no explicit environment. Tests now check all four. HOME and state paths can still identify a local account. The SSH profile keeps its agent socket. Install dependencies in the active interpreter because the worker no longer inherits PYTHONPATH.
- **Diagnostics.** The simulated error said “tor startup failed: FAKE-ORCHID-31”. A missing check-profile file printed its full path ending in the same marker. The new checks reject the marker. Startup detail is reduced. Other exceptions, third-party tools, shell history and process arguments remain outside these two checks.
- **Example logs.** The previous handbook command used SimpleHTTPRequestHandler. A loopback GET logged 127.0.0.1 and /?id=FAKE-ORCHID-31. The address was the local client. There is no evidence of a public origin IP leak. The replacement returned Hello from MOGRA with no request log in this test.
- **Example banner.** The same GET returned SimpleHTTP/0.6 Python/3.12.16. The replacement omitted Server. Existing deployments must switch examples to see this change.

## Reproduction and debugging

Start in the extracted source root with the intended interpreter and locally installed dependencies. Use a fresh test account. The following commands assume Linux and a disposable HOME. Do not invoke CI or network integration scripts for an offline run.

```sh
umask 077
lab=$(mktemp -d)
env -i PATH="$PATH" HOME="$lab" python -m unittest discover -v -s tests -p test_privacy.py
env -i PATH="$PATH" HOME="$lab" python -m unittest discover -v -s tests >"$lab/suite.log" 2>&1
```

1. The baseline used the guide's original handler in a temporary directory. A focused follow-up checked worker and SSH arguments plus listener capacity. An initial pilot assertion checked the environment after its fixture had exited. The corrected assertion requires an explicit environment.
2. The first revised run hit a Python argument-order error in the worker launcher. It was corrected and the modules compiled before the final run.
3. Final discovery ran 23 tests. All 13 privacy tests and nine existing tests passed. LocalCircuit.test_service failed at ssh-add with “Operation not permitted”. Do not count this as route coverage. Raw logs stayed local.

For router failures, confirm the named executable is installed, check the private state directory owner and free space, and check the configured port. For errno 2 verify the input path locally. Avoid sharing paths or unrestricted logs. For the SSH failure, the missing evidence is an authorized Linux integration run with a working local agent.

Python 3.12 and setuptools 84.2.1 built the wheel locally. pip installed it with --no-index --no-deps into an empty target. Checked CLI help, demo module, man page and metadata. The declared requirement is xsiar==0.8.1 and the build requirement is setuptools>=77. Tests used a local XSIAR reference tree whose equivalence to the release wheel was not verified. A fresh dependency-resolving installation, package hashes, advisory review and external CI were outside the run.

## Remaining risks

1. There is no egress trace. DNS, device-wide bypass, live circuit separation and startup or shutdown traffic remain unknown. The pilot has a separate routing model.
2. Local SOCKS and SAM ports, persistent room state, arguments, crash dumps and the site unlock material share a host trust boundary. Room and site labels should be synthetic.
3. A site can recognize an account, browser or cookie. Timing, length, TLS names, external resources and a custom origin can reveal more. The demo cannot filter another application.
4. The changed child environments and reduced diagnostics need a real startup and restart check. Test with private overlays and owned sites before drawing deployment conclusions.
