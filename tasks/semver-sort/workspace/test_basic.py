import unittest

from semver import sort_versions


class BasicSemverTest(unittest.TestCase):
    def test_simple(self):
        self.assertEqual(sort_versions(["1.2.0", "1.0.0", "1.1.0"]), ["1.0.0", "1.1.0", "1.2.0"])


if __name__ == "__main__":
    unittest.main()
