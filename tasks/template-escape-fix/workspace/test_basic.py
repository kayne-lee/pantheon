import unittest

from tmpl import render


class BasicTemplateTest(unittest.TestCase):
    def test_simple_sub(self):
        self.assertEqual(render("Hello {{ name }}!", {"name": "World"}), "Hello World!")


if __name__ == "__main__":
    unittest.main()
