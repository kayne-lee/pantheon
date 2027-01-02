import unittest

from urlnorm import normalize_url


class UrlNormTest(unittest.TestCase):
    def test_placeholder(self):
        self.assertEqual(normalize_url("https://example.com/"), "https://example.com/")


if __name__ == "__main__":
    unittest.main()
