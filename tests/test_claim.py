import unittest
from unittest.mock import patch, MagicMock
import claim

class TestClaimParsing(unittest.TestCase):
    def test_parse_claim_valid(self):
        m = claim.CLAIM_RX.search("/claim 123")
        self.assertIsNotNone(m)
        self.assertEqual(m.group(1), "123")

    def test_parse_claim_no_hash(self):
        m = claim.CLAIM_RX.search("/claim #456")
        self.assertIsNotNone(m)
        self.assertEqual(m.group(1), "456")

    def test_parse_claim_empty(self):
        m = claim.CLAIM_RX.search("/claim")
        self.assertIsNone(m)

    def test_parse_claim_invalid(self):
        m = claim.CLAIM_RX.search("hello /claim")
        self.assertIsNone(m)

    def test_parse_claim_none(self):
        m = claim.CLAIM_RX.search("just a comment")
        self.assertIsNone(m)


class TestClaimValidation(unittest.TestCase):
    def test_valid_username(self):
        self.assertTrue(re.match(r"^[\w-]+$", "alice-123"))

    def test_invalid_username(self):
        import re
        self.assertFalse(bool(re.match(r"^[\w-]+$", "alice/bob")))


class TestClaimHandling(unittest.TestCase):
    @patch("claim.gh_get")
    @patch("claim.comment")
    @patch("claim.assign")
    def test_handle_claim_success(self, mock_assign, mock_comment, mock_gh_get):
        mock_gh_get.side_effect = [
            {"state": "open"},
            []
        ]
        success, msg = claim.handle_claim(116, "alice")
        self.assertTrue(success)
        self.assertEqual(msg, "Claim success")
        mock_assign.assert_called_once_with(116, "alice")

    @patch("claim.gh_get")
    @patch("claim.comment")
    def test_handle_claim_issue_closed(self, mock_comment, mock_gh_get):
        mock_gh_get.return_value = {"state": "closed"}
        success, msg = claim.handle_claim(116, "alice")
        self.assertFalse(success)
        self.assertEqual(msg, "Issue closed")

    @patch("claim.gh_get")
    @patch("claim.comment")
    def test_handle_claim_already_claimed(self, mock_comment, mock_gh_get):
        mock_gh_get.side_effect = [
            {"state": "open"},
            [{"body": "✅ **@bob** a réclamé cette prime"}]
        ]
        success, msg = claim.handle_claim(116, "alice")
        self.assertFalse(success)
        self.assertEqual(msg, "Already claimed by another")


import re
if __name__ == "__main__":
    unittest.main()
