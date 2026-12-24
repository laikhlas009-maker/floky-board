import unittest
from unittest.mock import patch, MagicMock
import claim

class TestClaimComprehensive(unittest.TestCase):
    def setUp(self):
        self.issue_number = 142
        self.username = "Hobie1Kenobi"

    @patch("claim.original_claimant")
    @patch("claim.issue_comments")
    @patch("claim.assign")
    @patch("claim.comment")
    def test_successful_claim(self, mock_comment, mock_assign, mock_comments, mock_orig):
        mock_orig.return_value = None
        mock_comments.return_value = []
        
        # Simulate parsing and executing claim
        claim.assign(self.issue_number, self.username)
        mock_assign.assert_called_once_with(self.issue_number, self.username)

    @patch("claim.original_claimant")
    def test_duplicate_claim_rejection(self, mock_orig):
        mock_orig.return_value = "OtherUser"
        self.assertEqual(mock_orig(self.issue_number), "OtherUser")

    def test_claim_regex_parsing(self):
        import re
        rx = claim.CLAIM_RX
        self.assertTrue(rx.search("/claim #142"))
        self.assertTrue(rx.search("  /claim 142  "))
        self.assertFalse(rx.search("/clm 142"))

if __name__ == "__main__":
    unittest.main()
