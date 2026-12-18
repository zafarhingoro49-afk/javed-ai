"""Short-term conversation memory with optional SQLite persistence."""

import sqlite3
from threading import RLock


class MemoryStore:
    def __init__(self, sqlite_path: str | None = None, max_messages: int = 20) -> None:
        if max_messages < 2:
            raise ValueError("max_messages must be at least 2")
        self.sqlite_path = sqlite_path
        self.max_messages = max_messages
        self._sessions: dict[str, list[dict[str, str]]] = {}
        self._lock = RLock()
        if sqlite_path:
            with self._connect() as connection:
                connection.execute(
                    """CREATE TABLE IF NOT EXISTS messages (
                        session_id TEXT NOT NULL,
                        position INTEGER NOT NULL,
                        role TEXT NOT NULL,
                        content TEXT NOT NULL,
                        PRIMARY KEY (session_id, position)
                    )"""
                )

    def _connect(self) -> sqlite3.Connection:
        if not self.sqlite_path:
            raise RuntimeError("SQLite is disabled")
        connection = sqlite3.connect(self.sqlite_path)
        connection.row_factory = sqlite3.Row
        return connection

    def get(self, session_id: str) -> list[dict[str, str]]:
        with self._lock:
            if self.sqlite_path:
                with self._connect() as connection:
                    rows = connection.execute(
                        """SELECT role, content FROM messages
                           WHERE session_id = ? ORDER BY position DESC LIMIT ?""",
                        (session_id, self.max_messages),
                    ).fetchall()
                return [{"role": row["role"], "content": row["content"]} for row in reversed(rows)]
            return list(self._sessions.get(session_id, []))

    def append(self, session_id: str, role: str, content: str) -> None:
        if role not in {"user", "assistant"}:
            raise ValueError("role must be user or assistant")
        with self._lock:
            if self.sqlite_path:
                with self._connect() as connection:
                    last = connection.execute(
                        "SELECT COALESCE(MAX(position), -1) FROM messages WHERE session_id = ?",
                        (session_id,),
                    ).fetchone()[0]
                    connection.execute(
                        """INSERT INTO messages(session_id, position, role, content)
                           VALUES (?, ?, ?, ?)""",
                        (session_id, last + 1, role, content),
                    )
                    connection.execute(
                        """DELETE FROM messages WHERE session_id = ? AND position NOT IN (
                            SELECT position FROM messages WHERE session_id = ?
                            ORDER BY position DESC LIMIT ?
                        )""",
                        (session_id, session_id, self.max_messages),
                    )
                return
            messages = self._sessions.setdefault(session_id, [])
            messages.append({"role": role, "content": content})
            del messages[: -self.max_messages]

    def clear(self, session_id: str) -> None:
        with self._lock:
            if self.sqlite_path:
                with self._connect() as connection:
                    connection.execute("DELETE FROM messages WHERE session_id = ?", (session_id,))
            else:
                self._sessions.pop(session_id, None)
