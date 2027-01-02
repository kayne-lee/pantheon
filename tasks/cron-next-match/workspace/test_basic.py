from datetime import datetime
import unittest

from cron import next_run


class BasicCronTest(unittest.TestCase):
    def test_every_minute(self):
        start = datetime(2026, 1, 1, 10, 0, 30)
        self.assertEqual(next_run("* * * * *", start), datetime(2026, 1, 1, 10, 1, 0))


if __name__ == "__main__":
    unittest.main()
