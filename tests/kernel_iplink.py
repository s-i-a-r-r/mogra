"""Test the installed network CLI with two isolated Linux namespaces and real TUNs."""

from contextlib import ExitStack
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile
import time

PYTHON = sys.executable


def run(*args, **kwargs):
    result = subprocess.run(args, text=True, capture_output=True, timeout=25, **kwargs)
    if result.returncode:
        raise RuntimeError(f"{args[0]} failed ({result.returncode}): {result.stderr[-900:]}")
    return result.stdout


def wait_until(predicate, name):
    for _ in range(300):
        if predicate():
            return
        time.sleep(.1)
    raise RuntimeError('Timed out waiting for ' + name)


def main():
    if os.geteuid() != 0:
        raise SystemExit('Run on a disposable Linux CI host with namespace and TUN support')
    os.umask(0o077)
    token = secrets.token_hex(4)
    client, gateway, service = 'mgc-' + token, 'mge-' + token, 'mgs-' + token
    ipv6 = '--ipv6' in sys.argv[1:]
    visitor_ip, exit_ip = ('fd77::1','fd77::2') if ipv6 else ('10.77.0.1','10.77.0.2')
    exit_lan, service_ip = ('fd78::1','fd78::2') if ipv6 else ('198.51.100.1','198.51.100.2')
    service_net = 'fd78::/64' if ipv6 else '198.51.100.0/24'
    hostlen, netlen = ('/128','/64') if ipv6 else ('/32','/24')
    with tempfile.TemporaryDirectory(prefix='mogra-kernel-') as tmp, ExitStack() as stack:
        folder = Path(tmp)
        folder.chmod(0o711)  # sshd reads the authorized public key as the test login
        login_user = os.environ.get("SUDO_USER") or "root"
        def ip(ns, *args):
            return run('ip', '-n', ns, *args)
        def net(ns):
            return ['ip', 'netns', 'exec', ns]
        def launch(label, *args):
            path = folder / (label + '.log')
            log = stack.enter_context(path.open('w'))
            p = subprocess.Popen(args, stdout=log, stderr=subprocess.STDOUT,
                                 stdin=subprocess.DEVNULL, cwd=folder)
            def close():
                if p.poll() is None:
                    p.terminate()
                    try:
                        p.wait(5)
                    except subprocess.TimeoutExpired:
                        p.kill()
                        p.wait()
            stack.callback(close)
            return p, path
        def ready(process_and_log, marker):
            proc, log = process_and_log
            def available():
                if proc.poll() is not None:
                    raise RuntimeError(log.read_text(errors='replace')[-1500:])
                return marker in log.read_text(errors='replace')
            wait_until(available, marker)
        for ns in (client, gateway, service):
            run('ip', 'netns', 'add', ns)
            stack.callback(run, 'ip', 'netns', 'delete', ns)
            ip(ns, 'link', 'set', 'lo', 'up')
        ip(client, 'link', 'add', 'underlay', 'type', 'veth', 'peer', 'name', 'underlay', 'netns', gateway)
        ip(gateway, 'link', 'add', 'services', 'type', 'veth', 'peer', 'name', 'services', 'netns', service)
        for ns, address in ((gateway,exit_lan),(service,service_ip)):
            ip(ns,'link','set','services','up')
            ip(ns,'address','add',address+netlen,'dev','services',*(['nodad'] if ipv6 else []))
        knob = 'net.ipv6.conf.all.forwarding=1' if ipv6 else 'net.ipv4.ip_forward=1'
        run(*net(gateway),'sysctl','-qw',knob)
        ip(service,'route','add',visitor_ip+hostlen,'via',exit_lan,'dev','services')
        for ns, addr, tun_ip, peer in ((client,'192.0.2.1',visitor_ip,exit_ip),
                                        (gateway,'192.0.2.2',exit_ip,visitor_ip)):
            ip(ns, 'address', 'add', addr + '/24', 'dev', 'underlay')
            ip(ns, 'link', 'set', 'underlay', 'up')
            ip(ns, 'tuntap', 'add', 'dev', 'mgtest', 'mode', 'tun')
            ip(ns, 'link', 'set', 'mgtest', 'mtu', '1280', 'up')
            if ipv6:
                ip(ns, '-6', 'addr', 'add', tun_ip + hostlen, 'dev', 'mgtest', 'nodad')
                ip(ns, '-6', 'route', 'replace', peer + hostlen, 'dev', 'mgtest', 'src', tun_ip)
            else:
                ip(ns, 'addr', 'add', tun_ip, 'peer', peer + hostlen, 'dev', 'mgtest')
        ip(client,'route','add',service_net,'dev','mgtest')
        for alias in ('192.0.2.3/32','192.0.2.4/32'):
            ip(gateway, 'addr', 'add', alias, 'dev', 'underlay')
        agent = str(folder / 'agent')
        os.environ['SSH_AUTH_SOCK'] = agent
        launch('agent', 'ssh-agent', '-D', '-a', agent)
        wait_until(lambda: Path(agent).exists(), 'agent')
        relays=[]
        for i, addr in enumerate(('192.0.2.2','192.0.2.3','192.0.2.4')):
            def key(name):
                dst = folder / (name + str(i))
                run('ssh-keygen','-q','-t','ed25519','-N','','-f',dst)
                return dst, ' '.join(Path(str(dst)+'.pub').read_text().split()[:2])
            host,pin=key('host')
            login,pub=key('user')
            Path(str(login) + '.pub').chmod(0o644)
            run('ssh-add', login)
            permitted = f'192.0.2.{i+3}:2222' if i<2 else '127.0.0.1:17760'
            conf=folder / ('sshd'+str(i)+'.conf')
            conf.write_text(f"""ListenAddress {addr}
Port 2222
HostKey {host}
AuthorizedKeysFile {login}.pub
PidFile {folder}/sshd-{i}.pid
PermitRootLogin prohibit-password
PasswordAuthentication no
KbdInteractiveAuthentication no
UsePAM yes
StrictModes no
AllowTcpForwarding local
PermitOpen {permitted}
MaxSessions 0
""")
            ready(launch('sshd'+str(i),*net(gateway),'/usr/sbin/sshd','-D','-e','-f',conf),'Server listening')
            relays.append(dict(address=addr,port=2222,user=login_user,host_key=pin,client_key=pub))
        phrase=folder/'passphrase'
        phrase.write_text(secrets.token_urlsafe(32))
        pw=['--passphrase-file',str(phrase)]
        def xsiar(*args):
            return run(PYTHON,'-m','xsiar',*args,*pw,cwd=folder)
        for label in ('owner','visitor','publisher'):
            xsiar('sign-keygen',label)
        for holder in ('alice', 'bob'):
            xsiar('keygen',holder,'--sign','owner')
        room='ip-'+token
        (folder/'route.json').write_text(json.dumps(dict(version=1,listen_port=17650,tor_port=9050,
                                                         relays=relays,sites={})))
        xsiar('seal','route.json','route.xs3','--sign','owner','--to','alice','--to','bob',
              '--context','mogra/route/v1/'+room,'--i-understand-no-recovery')
        def cli(ns, role, local, peer, name, other):
            return [*net(ns),PYTHON,'-m','mogra','network',role,'--interface','mgtest',
                    '--local-ip',local,'--peer-ip',peer,'--identity',name+'.xsign',
                    '--peer-key',other+'.xverify','--identity-passphrase-file',str(phrase)]
        ready(launch('gateway',*cli(gateway,'serve',exit_ip,visitor_ip,'publisher','visitor'),
                     '--local-route',service_net),
              'IP peer listening')
        visitor=launch('visitor',*cli(client,'join',visitor_ip,exit_ip,'visitor','publisher'),
                       '--peer-route',service_net,
                       'route.xs3','--trust','owner','--key','alice','--key','bob','--room',room,*pw)
        try:
            ready(visitor,'IP link ready')
        except RuntimeError:
            for path in folder.glob('sshd*.log'):
                print(path.read_text(errors='replace')[-1200:], file=sys.stderr)
            raise
        run(*net(client),'ping','-c','2','-W','2',exit_ip)
        run(*net(client),'ping','-c','2','-W','2',service_ip)
        web=folder/'public'
        web.mkdir()
        (web/'index.html').write_text('mogra kernel path')
        ready(launch('http',*net(service),PYTHON,'-u','-m','http.server','8988','--bind',service_ip,
                     '--directory',web),'Serving HTTP')
        url_host = f'[{service_ip}]' if ipv6 else service_ip
        body=run(*net(client),'curl','--noproxy','*','--max-time','5','-fsS',f'http://{url_host}:8988/')
        assert body=='mogra kernel path'
        family = 'socket.AF_INET6' if ipv6 else 'socket.AF_INET'
        ready(launch('udp',*net(service),PYTHON,'-uc',
                     f'import socket; s=socket.socket({family},socket.SOCK_DGRAM); s.bind(({service_ip!r},8989)); '
                     'print("Listening"); data,src=s.recvfrom(512); s.sendto(data,src)'), 'Listening')
        run(*net(client),PYTHON,'-c',
            f'import socket; s=socket.socket({family},socket.SOCK_DGRAM); s.settimeout(5); '
            f's.sendto(b"kernel-udp",({service_ip!r},8989)); assert s.recvfrom(512)[0]==b"kernel-udp"')
        visitor[0].terminate()
        visitor[0].wait(8)
        check=subprocess.run([*net(client),'ping','-c','1','-W','1',service_ip],capture_output=True)
        assert check.returncode != 0
        assert not ip(client,'-6' if ipv6 else '-4','route','show','default').strip()
        print(f'IPv{6 if ipv6 else 4} kernel ICMP, HTTP and UDP to a separate subnet via three relays and XSIAR passed; disconnect verified.')


if __name__ == '__main__':
    main()
