"""Synthetic APK checks, without production credentials or Android SDK access."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import warnings
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
CHECK = ROOT / "android" / "verify_input.py"
BASE = ["AndroidManifest.xml", "classes.dex", "resources.arsc",
        "lib/arm64-v8a/libhev-socks5-tunnel.so", "lib/x86_64/libhev-socks5-tunnel.so"]


class Package(unittest.TestCase):
    def check_input(self, names, success=False):
        with tempfile.TemporaryDirectory() as tmp:
            blob = Path(tmp) / "aligned.bin"
            with warnings.catch_warnings(), ZipFile(blob, "w") as archive:
                warnings.filterwarnings("ignore", "Duplicate name:")
                for name in names:
                    archive.writestr(name, b"fixture")
            result = subprocess.run([sys.executable, CHECK, blob], capture_output=True)
            self.assertEqual(result.returncode, 0 if success else 1, result.stderr)

    def test_expected(self):
        self.check_input(BASE + ["assets/licenses/jni.txt", "res/drawable/jasmine.xml"], True)

    def test_missing(self):
        for name in BASE:
            with self.subTest(name=name):
                self.check_input([p for p in BASE if p != name])

    def test_unexpected(self):
        for name in ["room.key", "assets/root.crt", "assets/cache.p12", "META-INF/SIGNER.RSA",
                     "assets/other.apk", "classes2.dex", "lib/arm64-v8a/extra.so",
                     "assets/../config", "assets/fixture.test", "classes.dex"]:
            with self.subTest(name=name):
                self.check_input(BASE + [name])

    def test_release_checks_actual_input(self):
        for name in ("android", "android-release"):
            workflow = (ROOT / ".github/workflows" / (name + ".yml")).read_text()
            self.assertIn("python3 android/verify_input.py android/build/aligned.bin", workflow)
        self.assertLess(workflow.index("python3 android/verify_input.py"), workflow.index("echo \"digest="))
        self.assertLess(workflow.index("python3 android/verify_input.py aligned.bin"),
                        workflow.index("bash android/sign.sh aligned.bin"))


if __name__ == "__main__":
    unittest.main()
