import unittest

from parser import parse_csv


class BasicCsvTest(unittest.TestCase):
    def test_simple_rows(self):
        self.assertEqual(parse_csv("a,b,c\n1,2,3\n"), [["a", "b", "c"], ["1", "2", "3"]])


if __name__ == "__main__":
    unittest.main()
