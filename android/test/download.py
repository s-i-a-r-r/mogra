"""Test release verification with synthetic APK bytes and simulated SDK output."""
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import verify_release as release


class Download(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.apk = self.root / release.FILENAME
        self.apk.write_bytes(b"fixture")
        self.sums = self.root / "SHA256SUMS"
        self.record = hashlib.sha256(b"fixture").hexdigest() + "  " + release.FILENAME + "\n"
        self.sums.write_text(self.record)
        self.report = ("Number of signers: 1\nSigner #1 certificate SHA-256 digest: "
                       + release.CERT_SHA256 + "\n")
        self.package = ("package: name='net.xsiar.mogra' versionCode='" + release.CODE
                        + "' versionName='" + release.VERSION + "' platformBuildVersionCode='35'\n")
        sdk = patch.object(release, "sdk_output")
        self.sdk = sdk.start()
        self.addCleanup(sdk.stop)

    def check(self, report=None, package=None):
        self.sdk.side_effect = [self.report if report is None else report,
                                self.package if package is None else package]
        release.verify(self.root)

    def test_matching_release(self):
        self.check()
        self.assertEqual(self.sdk.call_args_list[0].args[:4],
                         ("apksigner", "verify", "--verbose", "--print-certs"))
        self.assertEqual(self.sdk.call_args_list[1].args[:3], ("aapt", "dump", "badging"))

    def test_refuse_wrong_checksum_or_filename_before_sdk(self):
        for text in ("", self.record * 2, self.record.replace(release.FILENAME, "../bad.apk"),
                     self.record.replace("  ", " *")):
            self.sums.write_text(text)
            with self.assertRaises(ValueError):
                self.check()
        self.sums.write_text(self.record)
        self.apk.write_bytes(b"changed")
        with self.assertRaises(ValueError):
            self.check()
        self.sdk.assert_not_called()

    def test_refuse_signer_mismatch_or_extra_signer(self):
        for report in ("", self.report.replace(release.CERT_SHA256, "0"*64),
                       self.report.replace("signers: 1", "signers: 2"),
                       self.report + self.report.replace("#1", "#2")):
            with self.assertRaises(ValueError):
                self.check(report=report)

    def test_refuse_wrong_package_and_version(self):
        for value in ("", self.package.replace("mogra", "other"),
                      self.package.replace(release.VERSION, "9.9.9"),
                      self.package.replace("versionCode='", "versionCode='9")):
            with self.assertRaises(ValueError):
                self.check(package=value)

    def test_sdk_failure_stops_verification(self):
        self.sdk.side_effect = subprocess.CalledProcessError(1, "apksigner")
        with self.assertRaises(subprocess.CalledProcessError):
            release.verify(self.root)
        self.assertEqual(self.sdk.call_count, 1)


if __name__ == "__main__":
    unittest.main()
