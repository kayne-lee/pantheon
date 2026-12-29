import unittest

from parser import parse_csv


class HiddenCsvTest(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(parse_csv(""), [])

    def test_quoted_commas_and_escaped_quotes(self):
        text = 'name,note\n"Smith, Jane","said ""hi"""\n'
        self.assertEqual(parse_csv(text), [["name", "note"], ["Smith, Jane", 'said "hi"']])

    def test_embedded_newline_and_crlf(self):
        text = 'a,b\r\n"line1\nline2",ok\r\n'
        self.assertEqual(parse_csv(text), [["a", "b"], ["line1\nline2", "ok"]])

    def test_empty_trailing_fields(self):
        self.assertEqual(parse_csv("a,,\n,b,\n"), [["a", "", ""], ["", "b", ""]])


if __name__ == "__main__":
    unittest.main()
