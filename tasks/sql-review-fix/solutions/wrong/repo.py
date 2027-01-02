"""Wrong fix: parameterizes queries but still leaks password_hash and skips owner check."""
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
            self.conn.execute("INSERT INTO users (username, password_hash) VALUES (?, ?)", (username, password_hash))

    def get_user(self, username):
        row = self.conn.execute(
            "SELECT id, username, password_hash FROM users WHERE username = ?", (username,)
        ).fetchone()
        return {"id": row[0], "username": row[1], "password_hash": row[2]} if row else None

    def add_note(self, owner, body):
        with self.conn:
            return self.conn.execute("INSERT INTO notes (owner, body) VALUES (?, ?)", (owner, body)).lastrowid

    def list_notes(self, owner):
        rows = self.conn.execute("SELECT id, body FROM notes WHERE owner = ? ORDER BY id", (owner,)).fetchall()
        return [{"id": r[0], "body": r[1]} for r in rows]

    def transfer_note(self, note_id, from_user, to_user):
        with self.conn:
            self.conn.execute("UPDATE notes SET owner = ? WHERE id = ?", (to_user, note_id))
