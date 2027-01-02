"""Parameterized SQLite user and note repository."""
import sqlite3


class NoteRepo:
    def __init__(self, path=":memory:"):
        self.conn = sqlite3.connect(path)
        with self.conn:
            self.conn.execute(
                "CREATE TABLE users (id INTEGER PRIMARY KEY, username TEXT UNIQUE, password_hash TEXT)"
            )
            self.conn.execute(
                "CREATE TABLE notes (id INTEGER PRIMARY KEY, owner TEXT, body TEXT)"
            )

    def create_user(self, username, password_hash):
        with self.conn:
            self.conn.execute(
                "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                (username, password_hash),
            )

    def get_user(self, username):
        row = self.conn.execute(
            "SELECT id, username FROM users WHERE username = ?",
            (username,),
        ).fetchone()
        if not row:
            return None
        return {"id": row[0], "username": row[1]}

    def add_note(self, owner, body):
        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO notes (owner, body) VALUES (?, ?)",
                (owner, body),
            )
            return cur.lastrowid

    def list_notes(self, owner):
        rows = self.conn.execute(
            "SELECT id, body FROM notes WHERE owner = ? ORDER BY id",
            (owner,),
        ).fetchall()
        return [{"id": r[0], "body": r[1]} for r in rows]

    def transfer_note(self, note_id, from_user, to_user):
        with self.conn:
            target = self.conn.execute(
                "SELECT 1 FROM users WHERE username = ?", (to_user,)
            ).fetchone()
            if not target:
                raise ValueError(f"Unknown target user: {to_user!r}")
            cur = self.conn.execute(
                "UPDATE notes SET owner = ? WHERE id = ? AND owner = ?",
                (to_user, note_id, from_user),
            )
            if cur.rowcount != 1:
                raise ValueError(f"Note {note_id} is not owned by {from_user!r}")
