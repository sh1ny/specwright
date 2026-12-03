"""The install evals' downloaded copy keeps this checkout's origin.

`sw update sw-install --download` locates the release through the download's `origin` and stops with
`no_github_origin` when there is none, so a copy of the tracked files alone would stop every successful
install eval before it installs anything.

Run: python -m unittest discover evals/git-workflow -p "test_fixtures_checkout.py"
"""
import subprocess
import tempfile
import unittest
from pathlib import Path

import fixtures


def origin(cwd):
    return subprocess.run(["git", "remote", "get-url", "origin"], cwd=cwd, capture_output=True, text=True)


class CopyCheckout(unittest.TestCase):
    def test_copy_has_the_checkout_origin(self):
        want = origin(fixtures.ROOT)
        if want.returncode != 0:
            self.skipTest("this checkout has no origin")
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            fixtures.copy_checkout(repo)
            self.assertTrue((repo / "specwright" / "docs" / "install.md").is_file())
            got = origin(repo / "specwright")
            self.assertEqual(got.returncode, 0, got.stderr)
            self.assertEqual(got.stdout.strip(), want.stdout.strip())


if __name__ == "__main__":
    unittest.main()
