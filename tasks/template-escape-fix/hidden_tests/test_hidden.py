import unittest

from tmpl import render


class HiddenTemplateTest(unittest.TestCase):
    def test_html_escaping_and_dotted_lookup(self):
        ctx = {"user": {"name": '<script>alert("x")</script>'}}
        out = render("<p>{{ user.name }}</p>", ctx)
        self.assertEqual(out, "<p>&lt;script&gt;alert(&quot;x&quot;)&lt;/script&gt;</p>")

    def test_triple_brace_raw_and_no_double_expansion(self):
        ctx = {"a": "{{ b }}", "b": "SECRET", "html": "<b>ok</b>"}
        self.assertEqual(render("{{ a }}|{{{ html }}}", ctx), "{{ b }}|<b>ok</b>")

    def test_missing_key_raises_key_error(self):
        with self.assertRaises(KeyError):
            render("Hi {{ user.missing }}", {"user": {}})


if __name__ == "__main__":
    unittest.main()
