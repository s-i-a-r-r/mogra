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
    return subprocess.run(args, check=True, text=True, capture_output=True, timeout=25, **kwargs).stdout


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
    client, gateway = 'mgc-' + token, 'mge-' + token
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
        for ns in (client, gateway):
            run('ip', 'netns', 'add', ns)
            stack.callback(run, 'ip', 'netns', 'delete', ns)
            ip(ns, 'link', 'set', 'lo', 'up')
        ip(client, 'link', 'add', 'underlay', 'type', 'veth', 'peer', 'name', 'underlay', 'netns', gateway)
        for ns, addr, tun_ip, peer in ((client,'192.0.2.1','10.77.0.1','10.77.0.2'),
                                        (gateway,'192.0.2.2','10.77.0.2','10.77.0.1')):
            ip(ns, 'address', 'add', addr + '/24', 'dev', 'underlay')
            ip(ns, 'link', 'set', 'underlay', 'up')
            ip(ns, 'tuntap', 'add', 'dev', 'mgtest', 'mode', 'tun')
            ip(ns, 'address', 'add', tun_ip, 'peer', peer + '/32', 'dev', 'mgtest')
            ip(ns, 'link', 'set', 'mgtest', 'mtu', '1280', 'up')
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
        ready(launch('gateway',*cli(gateway,'serve','10.77.0.2','10.77.0.1','publisher','visitor')),
              'IP peer listening')
        visitor=launch('visitor',*cli(client,'join','10.77.0.1','10.77.0.2','visitor','publisher'),
                       'route.xs3','--trust','owner','--key','alice','--key','bob','--room',room,*pw)
        try:
            ready(visitor,'IP link ready')
        except RuntimeError:
            for path in folder.glob('sshd*.log'):
                print(path.read_text(errors='replace')[-1200:], file=sys.stderr)
            raise
        run(*net(client),'ping','-c','2','-W','2','10.77.0.2')
        web=folder/'public'
        web.mkdir()
        (web/'index.html').write_text('mogra kernel path')
        ready(launch('http',*net(gateway),PYTHON,'-u','-m','http.server','8988','--bind','10.77.0.2',
                     '--directory',web),'Serving HTTP')
        body=run(*net(client),'curl','--noproxy','*','--max-time','5','-fsS','http://10.77.0.2:8988/')
        assert body=='mogra kernel path'
        ready(launch('udp',*net(gateway),PYTHON,'-uc',
                     'import socket; s=socket.socket(type=socket.SOCK_DGRAM); s.bind(("10.77.0.2",8989)); '
                     'print("Listening"); data,src=s.recvfrom(512); s.sendto(data,src)'), 'Listening')
        run(*net(client),PYTHON,'-c',
            'import socket; s=socket.socket(type=socket.SOCK_DGRAM); s.settimeout(5); '
            's.sendto(b"kernel-udp",("10.77.0.2",8989)); assert s.recvfrom(512)[0]==b"kernel-udp"')
        visitor[0].terminate()
        visitor[0].wait(8)
        check=subprocess.run([*net(client),'ping','-c','1','-W','1','10.77.0.2'],capture_output=True)
        assert check.returncode != 0
        assert not ip(client,'route','show','default').strip()
        print('Passed kernel ICMP, TCP HTTP and UDP across three SSH relays and XSIAR; disconnect verified.')


if __name__ == '__main__':
    main()
