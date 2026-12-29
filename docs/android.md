# MOGRA Pocket · Android client

**[Download MOGRA Pocket 0.3.0](https://github.com/s-i-a-r-r/mogra/releases/download/v0.3.0/MOGRA-Pocket-0.3.0.apk)** · [SHA256SUMS](https://github.com/s-i-a-r-r/mogra/releases/download/v0.3.0/SHA256SUMS) · [Verify the APK](#verify-a-release-download) · [Connection problems](#3--diagnose)

![Choose coverage, then a route](assets/pocket.svg)

[Stable releases](https://github.com/s-i-a-r-r/mogra/releases) · [Production checklist](production.md) · [Source](../android) · [Tests](testing.md) · [Termux alternative](apps.md#android-command-line)

**Requires Android 10+ on arm64 or x86-64 and an existing upstream.** Pocket is a local routing client. It has no embedded Tor, SSH, I2P or XSIAR engine. Verify the download, open the APK on the phone and follow Android’s installation prompts. Choose your provider and coverage below.

## 1 · Choose a route

| Button | Start first | What can pass |
| --- | --- | --- |
| Normal HTTPS | Stop Pocket | Regular Android networking. Pocket applies no HTTPS enforcement or privacy controls. |
| HTTPS + MOGRA | Forward a Linux room to port 17652 | Public names on TCP 443 through the room's Tor client. Blocks onion and native sites. |
| Tor | A Tor SOCKS listener on port 9050 with `IsolateSOCKSAuth` | Public HTTPS and v3 onion names. Pocket uses a fresh session key to derive a separate credential per hostname. |
| Tor + MOGRA | Forward an automatic Linux room to port 17652 | HTTPS and onion through the room’s Tor client. Native `.xsmog` through I2P and XSIAR on the host. |

**One Tor path.** The room modes add the hop to your own host. They do not chain two Tor circuits or apply XSIAR to ordinary websites. Your host can observe your address and destinations. A SOCKS greeting cannot prove who owns the listening port, verify Tor bootstrap or authenticate the upstream.

### Local Tor

Start the Tor provider in proxy-only mode. Match its SOCKS port in Pocket. The provider must support SOCKS username/password isolation. Another active Android VPN may be replaced when you approve Pocket. Avoid running both in VPN mode.

### Forwarded Linux room

On a private Linux host you administer, run `mogra service start` and `mogra status`. On Android, use a trusted SSH client with local forwarding. For example, after [verifying the host key](apps.md#private-linux-host), in Termux with OpenSSH installed, substitute your own user and server IP for the reserved example.

```sh
ssh -N -T -o StrictHostKeyChecking=yes -o ExitOnForwardFailure=yes \
  -L 127.0.0.1:17652:127.0.0.1:17650 sam@192.0.2.10
```

Keep the session open. The tunnel and Tor provider have their own lifecycles. Other local processes may reach an unauthenticated forward. Use a trusted device.

## 2 · Choose coverage

| Coverage | Select | What stays outside |
| --- | --- | --- |
| Browser | One installed HTTPS browser | Other browsers, external link handlers and other apps |
| One app | One installed launcher app | Other packages, subject to Android shared UIDs |
| System-wide | **Exclude the exact app running Tor or SSH** to prevent a loop | That app's entire traffic, other profiles and any Android exceptions |
| Manual SOCKS5 | Set proxy DNS, host `127.0.0.1`, port `17650`, username `mogra` and the displayed session password in each client | Any connection that ignores the proxy |

Press **Start proxy** and approve Android’s VPN request for the first three options. Wait for **VPN active** or **Listening**. Open the selected app and test a site you own. Verify the expected response and check the counters. Close the selected app before pressing **Stop proxy** or changing routes. On stop, Android can resume direct traffic immediately.

## 3 · Diagnose

| What you see | Check |
| --- | --- |
| Installation reports a package conflict | Check the installed app’s signing identity. A different signer prevents an in-place update. Removing an existing installation erases its local data. |
| Upstream unavailable | Start the provider first. Check the port, authentication mode and SSH session. Pocket probes only loopback. |
| Port 17650 is busy | Stop the conflicting proxy. The SSH forward on the phone belongs on 17652. |
| VPN failed at library | Use the signed release with the matching CPU architecture. |
| VPN failed at interface | Check Android VPN permission and conflicting always-on settings. |
| VPN active, site fails | Check proxy DNS or the VPN DNS path. Strict private DNS, encrypted DNS, cached IPs, literal addresses, UDP/QUIC and non-HTTPS public connections can fail. Restart the chosen app after connecting. |
| Wrong browser or app | Stop, choose coverage again and confirm the package name. In system mode select the upstream provider as the exclusion. |
| Password rejected | Show the latest password. It changes each start. No password goes to the clipboard automatically. |
| Room drops | Keep selected apps closed until the upstream has recovered. Check `mogra status` and `mogra doctor` on the host. Reconnect SSH if needed. |

**Limits.** The VPN requests both default routes. Its local DNS mapper assigns synthetic IPv4 addresses and passes hostnames to SOCKS. Raw IP destinations and UDP associations are rejected. Apps relying on direct IP, IPv6-only service, custom DNS or UDP can lose connectivity. The HTTPS check recognizes the start of a TLS handshake. Each app must still validate its certificates. Browser cookies, tracking, SNI, accounts, size and timing remain visible in their respective contexts. Android can end or revoke a VPN. Pocket has no persistent kill switch. Never assume startup, shutdown or a crashed process blocks all traffic.

## Build and inspect

Run `bash android/build.sh` on Linux with JDK 17, zip, OpenSSL, Git and Android SDK platform 35, Build Tools 35.0.0, NDK 28.2.13676358 and `sdkmanager` on PATH. Set `ANDROID_HOME`. The [workflow](../.github/workflows/android.yml) checks the signature and alignment, then runs a separate test APK on Android 15. Test APKs remain on the runner. A successful push to main stages only the unsigned package input, checksum and revision for one day in Actions. This inspection file cannot be installed. The protected release workflow builds and verifies a fresh input before signing. The [native build](../android/native.sh) pins [hev-socks5-tunnel](https://github.com/heiher/hev-socks5-tunnel/tree/b6a06542a08ab274074513228b8cb59bb03411eb) and its submodules. License files are included under `assets/licenses`. The JNI adapter passes the configuration directly to the engine in memory. Session credentials may remain in process memory. The application no longer writes a VPN session file.

## Verify a release download

Download the [APK](https://github.com/s-i-a-r-r/mogra/releases/download/v0.3.0/MOGRA-Pocket-0.3.0.apk) and [checksum](https://github.com/s-i-a-r-r/mogra/releases/download/v0.3.0/SHA256SUMS) from [v0.3.0](https://github.com/s-i-a-r-r/mogra/releases/tag/v0.3.0) into the same folder. Verification uses public information.

| Check | Expected for 0.3.0 |
| --- | --- |
| Files in one directory | `MOGRA-Pocket-0.3.0.apk` and `SHA256SUMS` |
| Package | `net.xsiar.mogra` · version 0.3.0 · build 2 |
| Signer | Exactly one, matching the public certificate below |

**APK file SHA-256 · 0.3.0**

```text
6bec36a5af7a59fe07202cbaf040550ae11c07a4357a2fa5cb85ac3f8cdb009f
```

**Signing certificate SHA-256** · This identifies the signing key. The APK file hash changes between builds. Keep a trusted copy of this fingerprint apart from the downloads.

```text
b4ca7f8a1b50239d262af1868b8e24830fc1b52a9b13762012a78c3b4ac909a9
```

On Linux or macOS, use Python 3.11+, a JDK and Android SDK Build Tools 35.0.0. Set `ANDROID_HOME` to the absolute SDK path. From a trusted checkout matching the release tag, run the [offline verifier](../android/verify_release.py) against the folder containing both downloads.

```sh
python3 -I android/verify_release.py "$HOME/Downloads"
```

| Result | Action |
| --- | --- |
| `PASS` | The file hash, Android signature, signer, package and version matched. Install only that verified file. This does not test network behavior. |
| Missing files or SDK | Check the filenames and the SDK path. Confirm both `apksigner` and `aapt` exist under `build-tools/35.0.0`. |
| Checksum mismatch | Stop. Retrieve the two matching release files again. Never rewrite the checksum to make it pass. |
| Signer, identity or version mismatch | Do not install. Check the tag and trusted fingerprint independently. Never import a P12 or disable verification. |

[Physical phone worksheet](device-test.md) · [Signing and updates](production.md) · [Network limits](testing.md#unverified-areas)
