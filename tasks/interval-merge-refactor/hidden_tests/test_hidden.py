import unittest

from intervals import merge_intervals, subtract_interval


class HiddenIntervalsTest(unittest.TestCase):
    def test_merge_unsorted_touching_and_empty(self):
        self.assertEqual(merge_intervals([]), [])
        self.assertEqual(merge_intervals([(5, 5), (3, 1)]), [])
        self.assertEqual(
            merge_intervals([(5, 8), (1, 3), (3, 5), (10, 12)]),
            [(1, 8), (10, 12)],
        )

    def test_subtract_splits_trims_and_removes(self):
        self.assertEqual(subtract_interval([(0, 10)], (3, 7)), [(0, 3), (7, 10)])
        self.assertEqual(subtract_interval([(0, 5), (5, 10)], (4, 6)), [(0, 4), (6, 10)])
        self.assertEqual(subtract_interval([(1, 4), (6, 9)], (0, 10)), [])
        self.assertEqual(subtract_interval([(1, 5)], (5, 5)), [(1, 5)])


if __name__ == "__main__":
    unittest.main()
