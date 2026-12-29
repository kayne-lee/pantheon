import unittest

from config import load_config


class HiddenConfigTest(unittest.TestCase):
    def test_comments_and_quoted_values(self):
        text = (
            "; leading semicolon comment\n"
            "[app]\n"
            "name = demo # inline comment\n"
            "color = \"#ff00aa\" ; trailing note\n"
            "note = \"a;b # c\"\n"
        )
        cfg = load_config(text)
        self.assertEqual(cfg, {"app": {"name": "demo", "color": "#ff00aa", "note": "a;b # c"}})

    def test_defaults_not_mutated_or_shared(self):
        defaults = {"timeout": "30"}
        cfg = load_config("[a]\nx = 1\n[b]\ny = 2\n", defaults=defaults)
        self.assertEqual(defaults, {"timeout": "30"})
        self.assertEqual(cfg["a"], {"timeout": "30", "x": "1"})
        self.assertEqual(cfg["b"], {"timeout": "30", "y": "2"})

    def test_key_before_section_raises(self):
        with self.assertRaises(ValueError):
            load_config("orphan = 1\n[a]\nx = 2\n")


if __name__ == "__main__":
    unittest.main()
