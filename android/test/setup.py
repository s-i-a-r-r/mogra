"""Exercise a disposable local signer with all GitHub operations mocked."""
from pathlib import Path
import secrets
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import setup_signing as setup


class SigningSetup(unittest.TestCase):
    def test_backup_and_upload(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(setup, "github") as github, patch("builtins.print"):
            root = Path(tmp)
            password = secrets.token_hex(24)
            store = root / "store"
            original = store / "mogra-pocket.p12"
            backup = root / "backup.p12"
            setup.create(store, password)
            with self.assertRaises(FileExistsError):
                setup.create(store, password)
            with self.assertRaises(SystemExit):
                setup.provision(original, original, password)
            backup.write_bytes(b"corrupt")
            with self.assertRaises(SystemExit):
                setup.provision(original, backup, password)
            github.assert_not_called()
            shutil.copyfile(original, backup)
            github.return_value = b'[{"name":"ANDROID_CERT_SHA256"}]'
            with self.assertRaises(SystemExit):
                setup.provision(original, backup, password)
            self.assertEqual(github.call_count, 1)
            github.reset_mock()
            github.return_value = b"[]"
            digest = setup.fingerprint(original, password)
            with patch("builtins.input", return_value=digest[:12]):
                setup.provision(original, backup, password)
            writes = [call for call in github.call_args_list if call.args[1] == "set"]
            self.assertEqual(len(writes), 5)
            self.assertEqual(writes[-1].args, ("variable", "set", setup.PIN))
            self.assertTrue(writes[-1].kwargs["data"] == digest.encode())
            self.assertTrue(all(password not in arg for call in writes for arg in call.args))
            self.assertEqual({call.args[2] for call in writes[:-1]}, {
                "ANDROID_KEYSTORE_BASE64", "ANDROID_STORE_PASSWORD", "ANDROID_KEY_PASSWORD", "ANDROID_KEY_ALIAS"})


if __name__ == "__main__":
    unittest.main()
