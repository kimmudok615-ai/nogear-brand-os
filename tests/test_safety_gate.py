import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.safety_gate import check_repo, hygiene_issues, scan_text


class SafetyGateTests(unittest.TestCase):
    def test_live_repository_is_clean(self):
        self.assertEqual(check_repo(ROOT), [])

    def test_allows_official_emails(self):
        samples = (
            "cs" + "@nogear.kr",
            "contact" + "@nogear.org",
            "kimmudok615-ai" + "@users.noreply.github.com",
            "user" + "@example.com",
        )
        for sample in samples:
            with self.subTest(sample=sample):
                self.assertEqual(scan_text(sample), [])

    def test_rejects_disallowed_email_phone_rrn_secret_and_local_path(self):
        cases = (
            ("EMAIL", "founder" + "@gmail.com"),
            ("PHONE", "010" + "-1234-5678"),
            ("RRN", "900101" + "-1234567"),
            ("GOOGLE_API_KEY", "AIza" + ("A" * 24)),
            ("GITHUB_TOKEN", "ghp_" + ("a" * 24)),
            ("PRIVATE_KEY_BLOCK", "-----BEGIN " + "PRIVATE KEY-----"),
            ("LOCAL_MAC_PATH", "/" + "Users" + "/demo/project"),
        )
        for expected_tag, sample in cases:
            with self.subTest(expected_tag=expected_tag):
                issues = scan_text(sample)
                self.assertTrue(
                    any(expected_tag in item for item in issues),
                    f"Expected {expected_tag} in {issues}",
                )

    def test_rejects_unhygienic_paths(self):
        for bad in (".env", ".env.local", "src/__pycache__/a.pyc", "node_modules/x.js", "pack.tar.gz"):
            with self.subTest(path=bad):
                self.assertTrue(hygiene_issues(Path(bad)))


if __name__ == "__main__":
    unittest.main()
