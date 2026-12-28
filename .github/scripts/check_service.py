"""Check the exact stable distribution name and version before publishing."""
from pathlib import Path
import re
import sys
import tomllib


def validate(project, version):
    if project["name"] != "mogra-service" or project["version"] != version:
        raise SystemExit("Expected the mogra-service version in pyproject.toml")
    if not re.fullmatch(r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}", version):
        raise SystemExit("Only stable major.minor.patch versions can be published")


if __name__ == "__main__":
    validate(tomllib.loads(Path("pyproject.toml").read_text())["project"], sys.argv[1])
