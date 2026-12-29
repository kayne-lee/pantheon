import unittest

from config import load_config


class BasicConfigTest(unittest.TestCase):
    def test_basic_section(self):
        cfg = load_config("[db]\nhost = localhost\nport = 5432\n")
        self.assertEqual(cfg, {"db": {"host": "localhost", "port": "5432"}})


if __name__ == "__main__":
    unittest.main()
