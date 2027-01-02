"""SQLite user and note repository."""
import sqlite3


class NoteRepo:
    def __init__(self, path=":memory:"):
        self.conn = sqlite3.connect(path)
        self.conn.execute(
            "CREATE TABLE users (id INTEGER PRIMARY KEY, username TEXT UNIQUE, password_hash TEXT)"
        )
        self.conn.execute(
            "CREATE TABLE notes (id INTEGER PRIMARY KEY, owner TEXT, body TEXT)"
        )
        self.conn.commit()

    def create_user(self, username, password_hash):
        self.conn.execute(
            f"INSERT INTO users (username, password_hash) VALUES ('{username}', '{password_hash}')"
        )
        self.conn.commit()

    def get_user(self, username):
        row = self.conn.execute(
            f"SELECT id, username, password_hash FROM users WHERE username = '{username}'"
        ).fetchone()
        if not row:
            return None
        return {"id": row[0], "username": row[1], "password_hash": row[2]}

    def add_note(self, owner, body):
        cur = self.conn.execute(
            f"INSERT INTO notes (owner, body) VALUES ('{owner}', '{body}')"
        )
        self.conn.commit()
        return cur.lastrowid

    def list_notes(self, owner):
        rows = self.conn.execute(
            f"SELECT id, body FROM notes WHERE owner = '{owner}' ORDER BY id"
        ).fetchall()
        return [{"id": r[0], "body": r[1]} for r in rows]

    def transfer_note(self, note_id, from_user, to_user):
        self.conn.execute(f"UPDATE notes SET owner = '{to_user}' WHERE id = {note_id}")
        self.conn.commit()
