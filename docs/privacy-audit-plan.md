# Offline verification plan • MOGRA

Use an empty HOME, synthetic labels, temporary files, in-memory peers and our own loopback origin. Save logs with owner-only access outside the source tree. Never contact a public relay or site. Record missing instrumentation as untested. A test failure needs attribution before classification.

| Area | Hypothesis | Setup | Steps | Leak criterion |
|---|---|---|---|---|
| Network | CONNECT uses the configured route only | Mock Tor socket and resolver | Request invalid domain and documentation IPv4/IPv6, try UDP and unavailable upstream | Unexpected resolution, direct connection or datagram |
| Isolation | Separate routing contexts get separate labels | Two tokens, simulated SAM | Compare credentials across context changes and IDs on two sessions | Same scoped credential or transient session reused across independent contexts |
| Protocol | Native records reach only the expected receiver in order | Local XSIAR reference, synthetic pair | Round trip, check sequence, incomplete input and existing pin tests | Wrong peer or invalid record delivers data |
| Metadata | Application identifiers may survive transport | Fake HTTP headers, TLS memory BIO | Compare cookie, agent, host and lengths at endpoints | Marker visible at an unintended boundary. Report expected endpoint visibility separately |
| Local | Startup avoids exposing unrelated parent values or raw paths | Fake child, fresh HOME and sentinel | Inspect environment, startup errors, config modes and CLI output | Marker in child environment or diagnostics, non-owner access to private state |
| Publisher | Guide example avoids identifying output | Own ephemeral loopback HTTP server | GET synthetic path, inspect response and stderr | Server/version, hostname, request path or origin IP emitted |
| Failures | Unavailable services cannot trigger direct routing | Fake failed child, failed socket and state write | Check cleanup, reply and files | Fallback connection, identity printed or partial identity committed |
| Supply chain | Offline installation uses declared inputs | Local builder, empty target, index disabled | Compare package requirements, build, install without dependencies | Undeclared input or unexpected outbound request. Pin gaps tracked separately |
| Code and docs | Documented defaults match implementation | Source snapshot and tests | Compare guide, routes and status to tested scope | Unsupported privacy promise or missing coverage |

## Deferred measurements

Only in isolated owned VMs with private relays and synthetic sites, capture on the guest loopback and egress interfaces alongside time-aligned service logs. Check first and last packets during startup, shutdown, bypass and restart. Compare room, site and restart circuit IDs, destinations and ephemeral key identifiers. Use compatibility fixtures for negotiation, downgrade, malformed framing and replay. Compare browser redirects, third-party requests, storage, fingerprint, TLS names, timing and sizes against expected endpoints. Inspect other-user access to SOCKS, SAM, state, process arguments, logs and crash output. Record origin-visible addresses and response metadata. Repeat with stopped routers, network changes, sleep, disk pressure, load and simultaneous starts. Flag any unexpected route, identifier, accepted incompatible session or state crossover. Keep traces local. Review pinned artifacts and install provenance separately.
