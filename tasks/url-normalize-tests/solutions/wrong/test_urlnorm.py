import unittest

from urlnorm import normalize_url


class UrlNormTest(unittest.TestCase):
    def test_lowercases_host_only(self):
        self.assertEqual(normalize_url("HTTPS://EXAMPLE.COM/"), "https://example.com/")


if __name__ == "__main__":
    unittest.main()
