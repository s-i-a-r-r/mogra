# Connect one app or several

[Platform setup](#platform-setup) · [Local routers](#local-routers) · [Private Linux host](#private-linux-host) · [One isolated app](#one-isolated-app) · [Diagnose](#diagnose)

![Choose the programs, the host and the destination](assets/apps.svg)

**Pick one listener per port.** The default address is `127.0.0.1:17650`. Use SOCKS5 and proxy DNS in each selected app. A hostname sent to the operating system before the SOCKS request can expose the lookup. Private SSH forwarding also requires reaching your gateway. A gateway hostname may be resolved locally.

## Platform setup

For the [Android APK](android.md), choose a local provider or forwarded room. For the command line, use Python 3.11 or newer. The commands below start in a checkout of [MOGRA](https://github.com/s-i-a-r-r/mogra). Each desktop example installs into a dedicated environment.

| System | Install from source | Check |
| --- | --- | --- |
| Linux | `python3 -m venv .venv` then `.venv/bin/python -m pip install .` | `.venv/bin/mogra connect --help` |
| macOS | `python3 -m venv .venv` then `.venv/bin/python -m pip install .` | `.venv/bin/mogra-client --help` |
| Windows PowerShell | `py -3.12 -m venv .venv` then `.\.venv\Scripts\python.exe -m pip install .` | `.\.venv\Scripts\mogra-client.exe --help` |
| Android / Pocket | [Android build and VPN scopes](android.md) | Choose a route and tap **Start proxy** |
| Android / Termux | Experimental source mode below | `python -m mogra.client --help` |

On Linux and macOS, activate with `. .venv/bin/activate`. In PowerShell use the executable path above in place of `mogra-client`. Use `curl.exe` for curl examples. The desktop commands use the same portable client.

### Android command line

In a current Termux environment, run the following in a private directory. This is a Python client for selected apps. It does not request Android VPN permission or install an APK. Android device behavior and background process survival remain untested.

```sh
pkg install python git openssh
git clone --depth 1 https://github.com/s-i-a-r-r/mogra.git
cd mogra
python -m mogra.client --help
python -m unittest discover -v -s tests -p test_client.py
```

For a locally managed Tor process, substitute its actual SOCKS port for 9050. Keep this terminal open.

```sh
python -m mogra.client --tor-port 9050
```

For a private Linux gateway, follow the host preparation below and run `python -m mogra.client --ssh user@host` instead. Both forms can run from source with only the Python standard library and the indicated external program. A remote automatic room handles XSIAR and I2P on the Linux host. Local native sites also need the XSIAR dependency and I2P SAM. That combination has not been validated on Android.

## Local routers

If you already run Tor, use its dedicated loopback SOCKS listener with `IsolateSOCKSAuth`. Do not point at an HTTP proxy or the Tor control port. Use a separate terminal per running client. Choose **one** option.

| What you have | Command | Available routes |
| --- | --- | --- |
| Debian or Ubuntu with Tor and i2pd installed | `mogra service start` | HTTPS, onion and native sites. MOGRA manages both processes. |
| Existing local Tor SOCKS port | `mogra-client --tor-port 9050` | HTTPS and v3 onion. Native requests fail locally. |
| Local Tor plus I2P SAM 3.1 and XSIAR | `mogra-client --tor-port 9050 --sam-port 7656` | All three visitor routes. Both routers must already be running. |

The numbers 9050 and 7656 are examples. Keep router ports private on loopback and different from the app listener. Foreground mode never launches or shuts down those routers. Ctrl+C stops the client. A failed router request does not trigger a direct connection in MOGRA.

Each portable client starts with a fresh random token. It derives a separate SOCKS credential per destination. The Tor process decides circuit use. Two clients sharing a router still share router state. For separate managed Linux rooms use `mogra start --room work --listen-port 17651` and `mogra stop --room work`.

## Private Linux host

Use a trusted single-user machine you administer. This mode adds a connection to your own host **before** the room chooses Tor or I2P. The host sees your client IP and SOCKS destinations. Your internet provider can see a connection to that host. SSH does not make the host an independent anonymity network.

1. On the host, start `mogra service start`, then check `mogra status` and `mogra doctor`.
2. Set up OpenSSH key access. Verify the host key fingerprint through a separate trusted channel and save the verified key in the client's known hosts. The SSH server must permit forwarding to the room's loopback port. Keep that port off the LAN.
3. On the client, replace the reserved example IP and username with your own. Leave the tunnel running.

```sh
mogra-client --ssh sam@192.0.2.10 --remote-port 17650 --listen-port 17652
```

4. In another terminal run `mogra-client --check --listen-port 17652`. Configure the chosen apps to use `127.0.0.1:17652` with remote DNS. Stop the apps before closing SSH.

The client invokes OpenSSH with strict host-key checking, no remote command, no agent forwarding and no user SSH configuration. Use `--identity PATH` for a key file and `--ssh-port PORT` for a different SSH port. Keep secrets out of command arguments. Local processes on either host may contact or replace loopback listeners. Stop if the host key changes unexpectedly.

## One isolated app

On supported Linux systems, install Bubblewrap and use an automatic room. The following example runs an installed program below `/usr`. Replace the example URL with your own HTTPS test site.

```sh
mogra app -- curl --fail --show-error https://example.org/
```

The process gets a temporary home, no ordinary host network interface, no host resolver configuration and a SOCKS bridge to its room. Programs that read `ALL_PROXY` or `all_proxy` receive `socks5h://127.0.0.1:17650`. Programs with a SOCKS settings dialog can use the same address inside the namespace. For a compatible graphical program add `--wayland` **before** the separator. This shares the compositor socket. For Firefox, prefer `mogra browser` for its separate profile and privacy preferences.

| Need | Example |
| --- | --- |
| Run inside another automatic room | `mogra app --room work -- curl --fail https://example.org/` |
| Select several desktop or phone apps | Set the same local SOCKS endpoint and proxy DNS in each app. |
| Keep two projects separate | Assign two Linux rooms and point each app to its own room port. Use separate app profiles. |
| App uses only UDP or ignores proxies | It cannot use the SOCKS path. A confined program may fail. An ordinary program may connect directly. |

The inner port stays 17650 even for a different room. Inside the namespace, stdin is closed and output is inherited. Downloads and configuration vanish when the session ends. Programs needing a persistent home, audio, D-Bus, X11 or direct networking may fail. Run trusted programs only. This is a network boundary, not a malware sandbox. A SOCKS-aware program outside the launcher retains normal device access.

## Diagnose

| Symptom | First check | Next step |
| --- | --- | --- |
| Command missing | `python -m pip show mogra-service` | Activate the environment or use the full executable path. |
| Wrong version | `python -m pip check` | Install from this checkout in a fresh environment. |
| Listener unavailable | `mogra doctor --listen-port 17650` | Match the running listener. For a tunnel, verify both ends and use its local port. |
| SOCKS answers but traffic fails | Check the app uses SOCKS5 and remote DNS. | Verify the Tor SOCKS port and isolation option. Use HTTPS on 443 with certificate checks. |
| Unexpected host key | Stop and verify the host fingerprint. | Never disable verification to get past the warning. |
| Native site fails | Verify both 52-character labels, site port and SAM setting. | Check publisher and origin separately. Allow time for tunnel formation. |
| App exits or hangs | Check the executable lives under /usr, supports SOCKS and needs no stdin. | Verify Bubblewrap and user namespaces. Check Wayland separately. |
| Phone backgrounding stops access | Return to the terminal and repeat `python -m mogra.client --check`. | Keep the client in the foreground. Recheck app settings after reconnecting. |
| You suspect a bypass | Stop the test app. In an isolated lab, stop MOGRA and repeat with a new synthetic request. | A successful uncached request indicates another path. A failed one cannot exclude DNS, UDP or background traffic. |

The doctor sends only a three-byte SOCKS greeting to loopback. It checks the reply format. It cannot authenticate the listener, prove a circuit was built or inspect app traffic. Use a fresh profile, synthetic markers and a site you control when testing. Keep captures private. Share only software versions, a redacted command, the failure stage and the exit code.

[All tests](testing.md) · [Service handbook](handbook.md) · [Browser limits](browser.md) · [Back to README](../README.md)

## When Tor stops intermittently

```mermaid
flowchart TD
  A["Close the affected app"] --> B{"Who runs Tor?"}
  B -->|Linux room| C{"mogra status"}
  C -->|Running| D["Check the listener with mogra doctor"]
  C -->|Stopped| E["Check Tor, i2pd and the room port"]
  E --> F["Start the room again"]
  F --> D
  B -->|Phone or portable client| G["Restore the provider or SSH forward"]
  G --> H["Check the selected upstream and port"]
  H --> I["Retry a fresh request to your test site"]
  D --> I
  I --> J{"Expected route observed?"}
  J -->|Yes| K["Reopen the selected app"]
  J -->|No| L["Keep the app closed and inspect local evidence"]
```

A running Linux automatic room waits **1, 3 and 9 seconds** before successive Tor replacements. Three replacements exhaust the budget for that room lifetime. Bootstrap can take longer than those delays. A failed launch, i2pd exit or exhausted budget can close the room. Explicit stop cancels recovery. Existing streams break, so check whether a request completed before trying it again.

For the default room, check `mogra status` and `mogra doctor`. For a room named `work` on port 17651, use `mogra status --room work` and `mogra doctor --listen-port 17651`. A valid SOCKS greeting alone cannot confirm a working circuit. Keep proxy DNS enabled and never switch to direct access as an automatic retry. See [Android provider recovery](android.md#3--diagnose).
