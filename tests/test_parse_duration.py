import unittest
from src.parse_duration import parse_duration


class TestParseDuration(unittest.TestCase):
    def test_parse_duration_with_days(self):
        self.assertEqual(parse_duration('1d'), 86400)
        self.assertEqual(parse_duration('2d 4h'), 2 * 86400 + 4 * 3600)
        self.assertEqual(parse_duration('1d 2h 3m 4s'), 86400 + 7200 + 180 + 4)

    def test_parse_duration_standard(self):
        self.assertEqual(parse_duration('30s'), 30)
        self.assertEqual(parse_duration('5m'), 300)
        self.assertEqual(parse_duration('2h'), 7200)

    def test_parse_duration_empty(self):
        self.assertEqual(parse_duration(''), 0)
        self.assertEqual(parse_duration(None), 0)


if __name__ == '__main__':
    unittest.main()
