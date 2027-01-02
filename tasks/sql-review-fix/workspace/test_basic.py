import unittest

from repo import NoteRepo


class BasicRepoTest(unittest.TestCase):
    def test_create_and_list(self):
        r = NoteRepo()
        r.create_user("alice", "hash1")
        nid = r.add_note("alice", "hello")
        self.assertEqual(r.list_notes("alice"), [{"id": nid, "body": "hello"}])


if __name__ == "__main__":
    unittest.main()
