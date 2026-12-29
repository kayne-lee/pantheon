import unittest

import tasks


class TasksPackTest(unittest.TestCase):
    def test_discovers_at_least_two_valid_tasks(self):
        found = tasks.discover_tasks()
        self.assertGreaterEqual(len(found), 2)
        ids = {t["id"] for t in found}
        self.assertIn("csv-quote-parser", ids)
        self.assertIn("lru-ttl-cache", ids)

    def test_every_task_passes_correct_and_fails_untouched_and_wrong(self):
        results = tasks.verify_all()
        self.assertGreaterEqual(len(results), 2)
        for res in results:
            with self.subTest(task=res["id"]):
                self.assertTrue(res["ok"], res["errors"])


if __name__ == "__main__":
    unittest.main()
