import unittest
from src.openvla_fix import openvla_execute

class TestOpenVLAFix(unittest.TestCase):
    def test_openvla_execution(self):
        result = openvla_execute()
        self.assertTrue(result)

if __name__ == '__main__':
    unittest.main()
