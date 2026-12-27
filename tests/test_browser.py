"""Browser boundary checks. No real sites or router processes."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from mogra import browser, _isolated


class Browser(unittest.TestCase):
    def test_profile(self):
        with tempfile.TemporaryDirectory() as d:
            _isolated.profile(Path(d), 12345)
            lines = (Path(d) / "user.js").read_text().splitlines()
            prefs = dict(json.loads("[" + s[10:-2] + "]") for s in lines)
            self.assertEqual(prefs["network.proxy.type"], 1)
            self.assertEqual(prefs["network.proxy.socks_port"], 12345)
            self.assertTrue(prefs["network.proxy.socks_remote_dns"])
            self.assertTrue(prefs["network.proxy.socks5_remote_dns"])
            self.assertEqual(prefs["network.trr.mode"], 5)
            self.assertTrue(prefs["privacy.resistFingerprinting"])
            self.assertTrue(prefs["webgl.disabled"])
            for k in ("media.peerconnection.enabled", "network.http.http3.enable",
                      "network.prefetch-next", "network.proxy.failover_direct"):
                self.assertFalse(prefs[k])

    def test_external_interface_refused(self):
        with patch("socket.if_nameindex", return_value=[(1, "lo"), (2, "eth0")]):
            with self.assertRaises(RuntimeError):
                _isolated.check_network()

    def test_mounts(self):
        cmd = browser.command(Path("/fixture/browser"), "/usr/bin/firefox", None)
        self.assertIn("--unshare-net", cmd)
        self.assertIn("--clearenv", cmd)
        self.assertIn("--die-with-parent", cmd)
        self.assertNotIn("--share-net", cmd)
        for item in ("/etc/resolv.conf", "/run", "/etc", "/home", "/tmp/.X11-unix", "/"):
            self.assertNotIn(item, [cmd[i+1] for i, v in enumerate(cmd) if v in ("--bind", "--ro-bind")])
        self.assertNotIn("DISPLAY", cmd)

    def test_debian_launcher_dependency(self):
        cmd = browser.command(Path("/fixture/browser"), "/usr/bin/firefox", None)
        if Path("/etc/alternatives/which").is_symlink():
            self.assertIn("/etc/alternatives/which", cmd)
        self.assertNotIn("/etc/alternatives", cmd)

    def test_bad_display(self):
        with patch.dict(os.environ, {"WAYLAND_DISPLAY": "../bus", "XDG_RUNTIME_DIR": "/tmp"}):
            with self.assertRaises(ValueError):
                browser.display()

    def test_missing_room_does_not_launch(self):
        with tempfile.TemporaryDirectory() as d, patch("subprocess.run") as run:
            with self.assertRaises(ValueError):
                browser.launch(Path(d))
            run.assert_not_called()
