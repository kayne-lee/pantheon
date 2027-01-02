import unittest

from graph import topo_sort


class HiddenGraphTest(unittest.TestCase):
    def test_lexicographical_tie_breaking_and_isolated_nodes(self):
        nodes = ["d", "c", "b", "a", "z"]
        edges = [("c", "a"), ("d", "b"), ("c", "a")]  # duplicate edge included
        self.assertEqual(topo_sort(nodes, edges), ["c", "a", "d", "b", "z"])

    def test_cycle_raises_value_error(self):
        with self.assertRaises(ValueError):
            topo_sort(["a", "b", "c"], [("a", "b"), ("b", "c"), ("c", "a")])

    def test_self_loop_raises_value_error(self):
        with self.assertRaises(ValueError):
            topo_sort(["a", "b"], [("a", "a")])


if __name__ == "__main__":
    unittest.main()
