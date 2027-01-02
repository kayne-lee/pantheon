import unittest

from patch import apply_patch


class BasicPatchTest(unittest.TestCase):
    def test_top_level_add(self):
        self.assertEqual(apply_patch({"a": 1}, [{"op": "add", "path": "/b", "value": 2}]), {"a": 1, "b": 2})


if __name__ == "__main__":
    unittest.main()
