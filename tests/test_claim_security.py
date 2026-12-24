import unittest
import claim

class TestClaimSecurity(unittest.TestCase):
    def test_claim_injection_safe(self):
        malicious_input = "/claim 116; rm -rf /"
        m = claim.CLAIM_RX.search(malicious_input)
        self.assertIsNotNone(m)
        self.assertEqual(m.group(1), "116")

    def test_headers_secure(self):
        self.assertIn("Authorization", claim.HEADERS)
        self.assertIn("X-GitHub-Api-Version", claim.HEADERS)
