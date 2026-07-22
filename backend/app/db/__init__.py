import sqlite3


def create_connection(path: str) -> sqlite3.Connection:
    """Open a SQLite connection wired for use behind an async web framework.

    ``check_same_thread=False`` because FastAPI may dispatch handlers on different
    worker threads; WAL journaling keeps reads from blocking writes.
    """
    connection = sqlite3.connect(path, check_same_thread=False)
    connection.execute("PRAGMA journal_mode=WAL")
    return connection
