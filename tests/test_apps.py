"""Selected-program checks with synthetic data and no public destinations."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from mogra import _isolated, browser


class Application(unittest.TestCase):
    def test_app_environment(self):
        with patch.dict(os.environ, {"NO_PROXY": "*", "no_proxy": "example.test",
                                     "HTTPS_PROXY": "http://example.test", "HOME": "/tmp/visitor"}):
            env = _isolated.application_env(6543)
        self.assertEqual(env["ALL_PROXY"], "socks5h://127.0.0.1:6543")
        self.assertEqual(env["all_proxy"], env["ALL_PROXY"])
        self.assertFalse({"NO_PROXY", "no_proxy", "HTTPS_PROXY"} & env.keys())

    def test_exec_boundary(self):
        cmd = browser.app_command(Path("/fixture/browser"), ["curl", "a b", "--flag"], None)
        self.assertIn("--unshare-net", cmd)
        self.assertIn("--clearenv", cmd)
        self.assertNotIn("--share-net", cmd)
        self.assertEqual(cmd[-4:], ["--app", str(Path("/usr/bin/curl").resolve()), "a b", "--flag"])
        self.assertNotIn("/home", cmd)
        self.assertNotIn("/etc/resolv.conf", cmd)

    def test_refuse_external_path(self):
        for app in ([], ["/tmp/custom"], ["./curl"], ["../curl"], ["/usr/bin/../../etc/passwd"]):
            with self.subTest(app=app), self.assertRaises(ValueError):
                browser.app_command(Path("/fixture/browser"), app, None)

    def test_no_room_no_launch(self):
        with tempfile.TemporaryDirectory() as folder, patch("subprocess.run") as run:
            with self.assertRaises(ValueError):
                browser.launch_app(Path(folder), ["curl"], False)
            run.assert_not_called()
