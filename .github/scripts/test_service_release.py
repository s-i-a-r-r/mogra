"""Check the service release boundary without any publishing credentials."""
from pathlib import Path
import tomllib
import unittest

from check_service import validate


class ServiceRelease(unittest.TestCase):
    def test_stable(self):
        p = tomllib.loads(Path("pyproject.toml").read_text())["project"]
        validate(p, p["version"])

    def test_invalid(self):
        p = dict(name="mogra-service", version="0.3.0")
        for version in ("0.3.0a1", "0.3.0rc1", "0.3.0+build", "00.3.0", "0.3", "0.3.0\n", ""):
            with self.subTest(version=version), self.assertRaises(SystemExit):
                validate(dict(p, version=version), version)
        with self.assertRaises(SystemExit):
            validate(p, "0.3.1")
        with self.assertRaises(SystemExit):
            validate(dict(p, name="other"), "0.3.0")


if __name__ == "__main__":
    unittest.main()
