import unittest

from patch import apply_patch


class HiddenPatchTest(unittest.TestCase):
    def test_nested_add_replace_remove_move_and_no_mutation(self):
        doc = {"user": {"name": "Alice", "tags": ["a", "b"]}, "a/b": {"~c": 1}}
        ops = [
            {"op": "add", "path": "/user/tags/-", "value": "c"},
            {"op": "replace", "path": "/user/name", "value": "Bob"},
            {"op": "move", "from": "/a~1b/~0c", "path": "/user/score"},
            {"op": "remove", "path": "/a~1b"},
        ]
        res = apply_patch(doc, ops)
        self.assertEqual(res, {"user": {"name": "Bob", "tags": ["a", "b", "c"], "score": 1}})
        # Original doc untouched.
        self.assertEqual(doc["user"]["name"], "Alice")
        self.assertEqual(doc["user"]["tags"], ["a", "b"])
        self.assertIn("a/b", doc)

    def test_errors_raise_value_error(self):
        for bad_op in (
            {"op": "remove", "path": "/missing"},
            {"op": "replace", "path": "/missing", "value": 1},
            {"op": "add", "path": "/arr/5", "value": 1},
            {"op": "bogus", "path": "/a"},
        ):
            with self.subTest(bad_op=bad_op):
                with self.assertRaises(ValueError):
                    apply_patch({"arr": [1]}, [bad_op])


if __name__ == "__main__":
    unittest.main()
