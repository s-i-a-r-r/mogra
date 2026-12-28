# Network capabilities and release criteria

Comparison baseline: the features described by the [Lokinet homepage](https://lokinet.org/), its [FAQ](https://lokinet.org/faq) and [desktop releases](https://github.com/oxen-io/lokinet/releases). The successor project describes itself as [Session Router, formerly Lokinet](https://github.com/session-foundation/session-router). MOGRA is independent. Similar functionality does not imply interoperability with .loki or equivalence of anonymity.

| Capability | MOGRA evidence and remaining work |
| --- | --- |
| Private websites and ordinary browsing | The 0.3.0a4 prerelease uses Tor for public HTTPS and .onion, and I2P plus XSIAR for native .xsmog. Deployment of .xsmog publishers over a self-discovering MOGRA network remains open. |
| General IP traffic for apps, including UDP | In [isolated Linux CI](testing.md#integration-checks), IPv4 and IPv6 carried HTTP, UDP echo and ping to a service subnet over three enrolled SSH relays. Disconnect behavior passed. Deployment on independently operated hosts remains open. |
| User-selectable exits and exit operation | An operator chooses a signed three-hop route and explicit allowed prefixes. Internet exit NAT, address policy, default-route and DNS setup, rollback and leak tests across both address families are outstanding. |
| Decentralized service nodes | The pilot enrolls known operator hosts. Public peer discovery, membership policy, bootstrap, churn handling and participation by independent operators remain open. |
| Human-readable network-wide names | Native .xsmog uses a key-backed address. Short aliases in legacy profiles are scoped to a room. A global name system needs ownership, renewal, update and conflict rules plus independent resolvers. |
| Multi-platform application traffic | Linux manages rooms and isolates individual programs. [Portable clients](apps.md) use existing local routers or an SSH link on Linux, Windows and macOS. The [Android pilot](android.md) offers browser, app and system VPN scopes plus manual SOCKS. A system route excludes the upstream app. Termux remains experimental. |
| Real-time voice, games and streaming | Packet support is preliminary. Measure throughput, latency, jitter and loss with actual applications on distinct hosts before making performance claims. |
| Location privacy and censorship resistance | Fixed routes and enrolled accounts expose metadata to their operators. Measure operational assumptions and obtain independent review before advertising public-network anonymity. |
| MOGRA-specific capabilities | XSIAR-authenticated private-site streams, destination-based selection between .onion, HTTPS and .xsmog, room isolation, encrypted signed route profiles and explicit per-peer IP prefixes. |

## Public-release decision

The alpha targets the features with linked test evidence. General availability still requires deployment and platform validation. MOGRA has its own package and publishing workflow. An installable Python package supplies the MOGRA commands; Tor, i2pd, Linux TUN facilities and operator infrastructure have their own installation and deployment requirements. Desktop installers, a public node network, staking or reward mechanisms, and any claim of superior anonymity are separate deliverables. No token, ledger or economic terms have been selected.
