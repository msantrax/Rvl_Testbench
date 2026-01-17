import unittest
import sys
import os

# Add the parent directory to the path so we can import the modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import Util

class TestUtil(unittest.TestCase):

    def test_get_md5(self):
        """Test that get_md5 returns the correct MD5 hash for a given string."""
        # Test with a known string
        test_string = "test_string"
        expected_md5 = "3474851a3410906697ec77337df7aae4"
        self.assertEqual(Util.get_md5(test_string), expected_md5)

        # Test with None (should generate a hash based on current time)
        md5_none = Util.get_md5(None)
        self.assertIsNotNone(md5_none)
        self.assertEqual(len(md5_none), 32)  # MD5 hashes are 32 characters long

    def test_string_builder(self):
        """Test the StringBuilder class."""
        # Initialize with a value
        sb = Util.StringBuilder("Hello")
        self.assertEqual(str(sb), "Hello")

        # Test iadd
        sb += " World"
        self.assertEqual(str(sb), "Hello World")

        # Test appendln
        sb.appendln("!")
        self.assertEqual(str(sb), "Hello World!\n\r")

        # Test appendind
        sb.appendind("Indented", 1)
        self.assertEqual(str(sb), "Hello World!\n\r  Indented")

if __name__ == '__main__':
    unittest.main()
