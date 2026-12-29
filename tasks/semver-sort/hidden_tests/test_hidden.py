import unittest

from semver import sort_versions


class HiddenSemverTest(unittest.TestCase):
    def test_numeric_major_minor_patch(self):
        self.assertEqual(
            sort_versions(["1.10.0", "1.2.0", "1.9.10", "1.9.2"]),
            ["1.2.0", "1.9.2", "1.9.10", "1.10.0"],
        )

    def test_prerelease_precedence(self):
        ordered = [
            "1.0.0-alpha",
            "1.0.0-alpha.1",
            "1.0.0-alpha.beta",
            "1.0.0-beta",
            "1.0.0-beta.2",
            "1.0.0-beta.11",
            "1.0.0-rc.1",
            "1.0.0",
        ]
        self.assertEqual(sort_versions(list(reversed(ordered))), ordered)

    def test_build_metadata_ignored_for_precedence(self):
        res = sort_versions(["1.0.0+20130313", "1.0.0-alpha+001", "1.0.1+exp"])
        self.assertEqual(res[0], "1.0.0-alpha+001")
        self.assertEqual(res[1], "1.0.0+20130313")
        self.assertEqual(res[2], "1.0.1+exp")

    def test_invalid_raises_value_error(self):
        for bad in ("1.2", "v1.0.0", "1.0.0-", "01.0.0"):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    sort_versions([bad])


if __name__ == "__main__":
    unittest.main()
