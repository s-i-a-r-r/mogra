# MOGRA private IP network pilot

**Development build 0.3.0a3.** This build adds a foreground IP link between two enrolled Linux endpoints. Operators supply three SSH relays. The client authenticates each relay against the signed XSIAR route profile. The two endpoint processes also authenticate each other using separately enrolled XSIAR verification keys. They exchange signed, encrypted packets. No Lokinet, Tor or I2P process participates in this IP path.

## How a packet travels

```mermaid
flowchart TD
    A["Selected application traffic"] --> T["Client Linux TUN"]
    T --> C["Client MOGRA: XSIAR record"]
    C --> E["Operator entry relay"]
    E --> M["Operator middle relay"]
    M --> X["Operator exit relay"]
    X --> P["Exit MOGRA: verify and decrypt"]
    P --> O["Exit Linux TUN"]
```

Linux routing selects the packets. MOGRA checks their addresses, wraps each packet in an XSIAR record and sends it down nested OpenSSH connections. On arrival, the peer verifies the record and its source and destination policy before writing the packet to its TUN. Point-to-point IP addresses work by default; wider prefixes require explicit configuration on both ends. The peer process listens only on loopback at the exit.

## Private trial on one Linux machine

Use a disposable Ubuntu Linux virtual machine with Python 3.11 or newer, the TUN driver, OpenSSH client/server, iproute2, iputils-ping and curl installed. Run these commands from the extracted source directory. Administrator access is needed to create the isolated network namespaces and attach the virtual devices.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install .
test -c /dev/net/tun
sudo install -d -m 0755 /run/sshd
sudo .venv/bin/python tests/kernel_iplink.py
sudo .venv/bin/python tests/kernel_iplink.py --ipv6
```

Each invocation creates temporary client, gateway and service networks on the same machine, starts three SSH relays with disposable keys, and establishes the XSIAR link. It pings the peer and a service on a second subnet, fetches a page, exchanges a UDP datagram, disconnects, and checks that the service becomes unreachable. A passing run prints the address family and `disconnect verified`. The fixture closes its processes and removes the namespaces on normal exit. It uses no public relay, external exit or public service address.

## Set up two endpoints

Use separate Linux hosts with TUN support for the client and exit. Install the development checkout on both with Python 3.11+, then activate the environment. Install iproute2, openssh-client and iputils-ping on the client and exit. Provision entry, middle and exit SSH accounts using the [signed profile guide](../SSH-PROFILES.md). In the exit account's PermitOpen configuration, allow **127.0.0.1:17760**. Select the exit by selecting its signed profile. The example uses room default and the holder names alice and bob. When sealing a new route with XSIAR 0.8.1, include `--i-understand-no-recovery` if the CLI requests it.

Generate a signing identity at each endpoint with `xsiar sign-keygen client` and `xsiar sign-keygen exit` respectively. Verify and exchange the resulting .xverify files through your existing administrative channel. Keep .xsign files and passphrases on their originating machines. The signed SSH profile author and these two endpoint identities have separate roles.

Run once on the **client** to create a persistent, user-owned interface. Repeat the commands on the **exit** using 10.77.0.2 as the local address and 10.77.0.1 as the peer. Choose a different unused address pair if your networks already use these addresses.

```sh
sudo ip tuntap add dev mgpilot mode tun user "$(id -un)"
sudo ip address add 10.77.0.1 peer 10.77.0.2/32 dev mgpilot
sudo ip link set dev mgpilot mtu 1280 up
```

### Exit terminal

```sh
mogra network serve --interface mgpilot --local-ip 10.77.0.2 \
  --peer-ip 10.77.0.1 --identity exit.xsign --peer-key client.xverify
```

### Client terminal

Load the SSH keys into your SSH agent. Start the new command directly. The browser room can run separately. The profile's signed relay entries determine the entire SSH path; the browser listening port is unused for this link.

```sh
mogra network join route.xs3 --trust owner --key alice --key bob \
  --interface mgpilot --local-ip 10.77.0.1 --peer-ip 10.77.0.2 \
  --identity client.xsign --peer-key exit.xverify
```

A successful connection prints **IP link ready** after the exit attaches its TUN, the peers authenticate, and the client attaches its TUN. Both foreground processes must stay running. One connection is accepted per exit process. For automation, --identity-passphrase-file reads the local signing passphrase from an owner-only file. The separate --passphrase-file option on join is for the route holders.

## Verify on actual hosts

1. On the client, run `ip route get 10.77.0.2` and verify it names mgpilot. Run `ping -c 3 10.77.0.2`. ICMP permissions and the exit firewall must allow this probe.
2. For TCP, run `python -c 'from http.server import HTTPServer; from mogra.demo_origin import Page; HTTPServer(("10.77.0.2",8080),Page).serve_forever()'` only on the isolated test exit using its assigned TUN address. On the client run `curl --noproxy '*' http://10.77.0.2:8080/`. This request uses the OS route.
3. For UDP, run the receiver below on the exit, followed by the sender on the client. Both should print the same payload.

```sh
# Exit
python3 - <<'PY'
import socket
with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
    s.bind(("10.77.0.2", 8989))
    msg, addr = s.recvfrom(512)
    print(msg)
    s.sendto(msg, addr)
PY

# Client, in another terminal
python3 - <<'PY'
import socket
with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
    s.settimeout(10)
    s.sendto(b"mogra-pilot", ("10.77.0.2", 8989))
    print(s.recvfrom(512)[0])
PY
```

4. Stop the client process with Ctrl-C. With the peer-only route still installed, repeat the application request and check that it fails. Stop the exit process. Remove the dedicated interface on each host with `sudo ip tuntap del dev mgpilot mode tun` after testing.

For IPv6, configure a dedicated interface on each side with local /128 addresses from your own unused IPv6 prefix. Install an explicit /128 route to the other endpoint on that TUN, setting the local tunnel address as the preferred source. For example, on the visitor run `sudo ip -6 route replace fd77::2/128 dev mgpilot src fd77::1` after assigning fd77::1/128 and bringing the TUN up. Reverse the addresses on the exit. Pass the matching IPv6 addresses to serve and join. The pilot transports one address family per invocation.

## Select an exit prefix

If the exit operator controls a test service subnet, add its CIDR to the client's --peer-route and the exit's --local-route options; for example `--peer-route 192.0.2.0/24` and `--local-route 192.0.2.0/24`. Each option is repeatable. The OS routing tables must also send the selected prefix through the TUN. The exit administrator must separately provide appropriate forwarding, firewall rules and a return route or NAT. The pilot installs no DNS settings or default route. Keep a direct route to the first relay. A global exit, kill switch, automatic DNS handling and device-wide coverage require additional implementation and testing.

## Diagnose the stage that failed

| Observation | Next check |
| --- | --- |
| TUN missing or attachment denied | Verify /dev/net/tun exists. Confirm the named interface exists, is assigned to the current account and is free. Check the MTU is 1280. |
| Route fails to open | Check signed room context, holder keys and trusted signer. Inspect ssh-add -l, all three pinned SSH host keys and exit PermitOpen for the configured port. |
| Exit listener starts but client cannot authenticate | Compare the .xverify files against the enrolled identities. Check that the exit and client have opposite peer roles and distinct keys. |
| Link ready but packets fail | Check both endpoint addresses and address families, both routes, firewall and configured prefixes. Use ip -s link show mgpilot on each host. |
| Latency is high for voice or games | This pilot carries IP packets over a reliable SSH byte stream and encrypts each packet with XSIAR. Loss can delay later packets. Real-time performance is unmeasured. |

The client authenticates to its relays with persistent SSH accounts. The exit sees the tunnel source and destination IPs and the enrolled peer identity. A fixed private circuit has a different privacy model from a public anonymity network. Keep application TLS enabled where appropriate.

## Verification status

Local tests exchanged IPv4 and IPv6 packet fixtures in both directions using real XSIAR operations, a TCP connection, and datagram sockets in place of TUN devices. Protocol fields exercised TCP, UDP and ICMP/ICMPv6. Checks cover a mismatched peer signing identity, packet-size and address validation, and opted-in subnet routing. A separate [Linux CI test](https://github.com/s-i-a-r-r/mogra/actions/runs/52116034019) used real TUN devices and three SSH relay processes in isolated namespaces. Both IPv4 and IPv6 carried ICMP, an HTTP fetch and a UDP echo to a different subnet behind the selected exit. Disconnecting made that subnet unreachable in the test. Internet NAT, public relays and performance on independently operated hosts remain unverified.

```sh
python -m unittest discover -s tests -p test_iplink.py -v
python -m unittest discover -s tests -p test_native.py -v
```
