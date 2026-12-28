"""Release metadata and device approval checks. Runs without any secrets."""
import pathlib
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]


class StableOnly(unittest.TestCase):
    def run_gate(self, version="0.3.0", sha="a"*40, verified="a"*40):
        return subprocess.run([sys.executable, "android/release_check.py", version, sha, verified],
                              cwd=ROOT, capture_output=True, text=True).returncode

    def test_stable_match(self):
        import tomllib
        version = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]
        self.assertEqual(self.run_gate(version), 0)

    def test_reject_prerelease_or_mismatch(self):
        for version in ("0.3.0a4", "0.3.0-pilot1", "0.3.0rc1", "0.3.0+dev", "0.3.0\n", "0.3.1.1", "99.99.99"):
            self.assertNotEqual(self.run_gate(version), 0)

    def test_reject_missing_or_stale_device_result(self):
        for sha, verified in [("", ""), ("a"*40, ""), ("a"*40, "b"*40), ("main", "main")]:
            self.assertNotEqual(self.run_gate(sha=sha, verified=verified), 0)

    def test_no_disk_session(self):
        tunnel = (ROOT / "android/src/Tunnel.java").read_text()
        self.assertNotIn("session.yml", tunnel)
        self.assertNotIn("FileOutputStream", tunnel)
        self.assertIn("TProxyStartService(yaml,", tunnel)


if __name__ == "__main__":
    unittest.main()
