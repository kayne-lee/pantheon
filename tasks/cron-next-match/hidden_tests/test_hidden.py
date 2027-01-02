from datetime import datetime
import unittest

from cron import next_run


class HiddenCronTest(unittest.TestCase):
    def test_step_and_range_minutes(self):
        start = datetime(2026, 3, 10, 14, 15, 0)
        # Strictly after 14:15 -> 14:30
        self.assertEqual(next_run("*/15 * * * *", start), datetime(2026, 3, 10, 14, 30, 0))
        self.assertEqual(next_run("10-20/5 14 * * *", datetime(2026, 3, 10, 14, 11)), datetime(2026, 3, 10, 14, 15, 0))

    def test_weekday_sunday_as_0_and_7(self):
        # 2026-01-03 is Saturday; next Sunday is 2026-01-04
        sat = datetime(2026, 1, 3, 23, 0)
        self.assertEqual(next_run("0 9 * * 0", sat), datetime(2026, 1, 4, 9, 0))
        self.assertEqual(next_run("0 9 * * 7", sat), datetime(2026, 1, 4, 9, 0))

    def test_month_rollover_and_list(self):
        start = datetime(2026, 12, 31, 23, 59)
        self.assertEqual(next_run("0 0 1 1 *", start), datetime(2027, 1, 1, 0, 0))
        self.assertEqual(next_run("5,45 8 * * *", datetime(2026, 5, 1, 8, 5)), datetime(2026, 5, 1, 8, 45))

    def test_invalid_expressions_raise_value_error(self):
        for bad in ("* * *", "60 * * * *", "* * * * */0", "10-5 * * * *"):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    next_run(bad, datetime(2026, 1, 1, 0, 0))


if __name__ == "__main__":
    unittest.main()
