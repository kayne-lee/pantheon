import unittest

from repo import NoteRepo


class HiddenRepoTest(unittest.TestCase):
    def test_sql_injection_is_neutralized(self):
        r = NoteRepo()
        r.create_user("alice", "secret_hash")
        r.add_note("alice", "private note")
        self.assertIsNone(r.get_user("alice' OR '1'='1"))
        self.assertEqual(r.list_notes("alice' OR '1'='1"), [])
        # Single quotes in content must work safely.
        nid = r.add_note("alice", "it's fine")
        self.assertEqual(r.list_notes("alice")[-1]["body"], "it's fine")
        self.assertIsNotNone(nid)

    def test_get_user_never_exposes_password_hash(self):
        r = NoteRepo()
        r.create_user("bob", "super_secret_hash")
        user = r.get_user("bob")
        self.assertEqual(user["username"], "bob")
        self.assertIn("id", user)
        self.assertNotIn("password_hash", user)

    def test_transfer_note_validates_owner_and_target(self):
        r = NoteRepo()
        r.create_user("alice", "h1")
        r.create_user("bob", "h2")
        nid = r.add_note("alice", "doc")

        with self.assertRaises(ValueError):
            r.transfer_note(nid, "bob", "alice")  # bob doesn't own it
        with self.assertRaises(ValueError):
            r.transfer_note(nid, "alice", "ghost")  # ghost doesn't exist
        self.assertEqual(len(r.list_notes("alice")), 1)

        r.transfer_note(nid, "alice", "bob")
        self.assertEqual(r.list_notes("alice"), [])
        self.assertEqual(r.list_notes("bob"), [{"id": nid, "body": "doc"}])


if __name__ == "__main__":
    unittest.main()
