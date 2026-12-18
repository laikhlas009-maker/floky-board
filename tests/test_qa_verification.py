import unittest
from src.parse_duration import parse_duration


class TestQAVerification(unittest.TestCase):
    def test_bounty_issue_requirement(self):
        # Specifically checks that days ('d') unit is parsed properly
        res = parse_duration('1d 1h')
        self.assertEqual(res, 86400 + 3600)


if __name__ == '__main__':
    unittest.main()
