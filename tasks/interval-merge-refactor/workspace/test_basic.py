import unittest

from intervals import merge_intervals


class BasicIntervalsTest(unittest.TestCase):
    def test_simple_overlap(self):
        self.assertEqual(merge_intervals([(1, 4), (2, 6)]), [(1, 6)])


if __name__ == "__main__":
    unittest.main()
