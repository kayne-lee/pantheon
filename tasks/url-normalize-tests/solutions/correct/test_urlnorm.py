import unittest

from urlnorm import normalize_url


class UrlNormTest(unittest.TestCase):
    def test_lowercases_scheme_host_and_strips_default_ports(self):
        self.assertEqual(normalize_url("HTTP://Example.COM:80/a"), "http://example.com/a")
        self.assertEqual(normalize_url("HTTPS://Example.COM:443/a"), "https://example.com/a")
        self.assertEqual(normalize_url("https://example.com:8443/a"), "https://example.com:8443/a")

    def test_resolves_dot_segments_sorts_query_and_drops_fragment(self):
        self.assertEqual(
            normalize_url("https://example.com/a/b/../c/./d?z=1&a=2#top"),
            "https://example.com/a/c/d?a=2&z=1",
        )


if __name__ == "__main__":
    unittest.main()
