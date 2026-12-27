"""Run the installed MOGRA test suite and append a results table to GitHub Actions."""

import os
from pathlib import Path
import sys
import unittest


class Results(unittest.TextTestResult):
    def startTestRun(self):
        super().startTestRun()
        self.outcomes = {}

    def startTest(self, test):
        # A failed subtest or an interrupted method must never appear as a pass.
        self.outcomes[test] = "Failed"
        super().startTest(test)

    def addSuccess(self, test):
        self.outcomes[test] = "Passed"
        super().addSuccess(test)

    def addSkip(self, test, reason):
        if test in self.outcomes:
            self.outcomes[test] = "Skipped"
        super().addSkip(test, reason)

    def table(self, title):
        passed = list(self.outcomes.values()).count("Passed")
        yield f"### {title} · {passed}/{self.testsRun} passed"
        yield ""
        yield "| Module | Test | Result |"
        yield "| --- | --- | --- |"
        for test, outcome in self.outcomes.items():
            # Never copy tracebacks, test input, environment values or skip reasons.
            module, _, method = test.id().rpartition(".")
            yield f"| `{module}` | `{method}` | {outcome} |"
        yield ""


def main():
    titles = {"local": "Loopback suite", "tor": "Private Tor suite", "wheel": "Installed wheel"}
    title = titles[sys.argv[1]]
    tests = unittest.defaultTestLoader.discover(str(Path(__file__).resolve().parent))
    result = unittest.TextTestRunner(verbosity=2, resultclass=Results).run(tests)
    if summary := os.getenv("GITHUB_STEP_SUMMARY"):
        with open(summary, "a", encoding="utf-8") as stream:
            print(*result.table(title), sep="\n", file=stream)
    # All CI runners provision the SSH integration prerequisites.
    return int(not result.wasSuccessful() or not result.testsRun or bool(result.skipped))


if __name__ == "__main__":
    sys.exit(main())
