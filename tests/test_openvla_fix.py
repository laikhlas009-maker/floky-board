#!/usr/bin/env python3
"""
Tests for the OpenVLA execution restoration module.
"""

import unittest
from unittest.mock import patch
import sys
import os

# Add the src directory to the path so we can import the module
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from openvla_fix import OpenVLAExecutor, ActionOutput


class TestOpenVLAExecutor(unittest.TestCase):
    """Test cases for the OpenVLAExecutor class."""

    def setUp(self):
        """Set up test fixtures."""
        self.executor = OpenVLAExecutor()

    def test_initialization(self):
        """Test that the executor initializes successfully."""
        result = self.executor.initialize()
        self.assertTrue(result)
        self.assertTrue(self.executor.is_initialized)

    def test_execute_without_initialization(self):
        """Test that executing without initialization raises an error."""
        with self.assertRaises(RuntimeError):
            self.executor.execute([1.0, 2.0, 3.0])

    def test_execute_with_empty_input(self):
        """Test that executing with an empty input raises an error."""
        self.executor.initialize()
        with self.assertRaises(ValueError):
            self.executor.execute([])

    def test_execute_with_invalid_input(self):
        """Test that executing with invalid input raises an error."""
        self.executor.initialize()
        with self.assertRaises(ValueError):
            self.executor.execute([1.0, "invalid", 3.0])

    def test_execute_success(self):
        """Test successful execution."""
        self.executor.initialize()
        input_tensor = [1.0, 2.0, 3.0]
        actions = self.executor.execute(input_tensor)
        
        self.assertEqual(len(actions), 4)
        self.assertIsInstance(actions[0], ActionOutput)
        self.assertEqual(actions[0].action_id, 0)
        self.assertEqual(actions[0].values, [1.0, 2.0, 3.0])
        self.assertAlmostEqual(actions[0].confidence, 0.95)

    def test_get_last_actions(self):
        """Test retrieving the last executed actions."""
        self.executor.initialize()
        input_tensor = [1.0, 2.0, 3.0]
        self.executor.execute(input_tensor)
        
        last_actions = self.executor.get_last_actions()
        self.assertEqual(len(last_actions), 4)

    def test_reset(self):
        """Test resetting the executor state."""
        self.executor.initialize()
        input_tensor = [1.0, 2.0, 3.0]
        self.executor.execute(input_tensor)
        
        self.executor.reset()
        self.assertFalse(self.executor.is_initialized)
        self.assertEqual(len(self.executor.get_last_actions()), 0)


if __name__ == "__main__":
    unittest.main()
