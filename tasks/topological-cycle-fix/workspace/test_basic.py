import unittest

from graph import topo_sort


class BasicGraphTest(unittest.TestCase):
    def test_chain(self):
        self.assertEqual(topo_sort(["a", "b", "c"], [("a", "b"), ("b", "c")]), ["a", "b", "c"])


if __name__ == "__main__":
    unittest.main()
