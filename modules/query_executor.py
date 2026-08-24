import sqlite3
from pathlib import Path


DB_PATH = Path(__file__).resolve().parent.parent / "database" / "demo.db"


def execute_preview(query: str) -> list[dict]:
    if not query.lstrip().upper().startswith("SELECT"):
        raise PermissionError("Only SELECT previews can be executed.")
    uri = f"file:{DB_PATH.as_posix()}?mode=ro"
    with sqlite3.connect(uri, uri=True) as connection:
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA query_only = ON")
        cursor = connection.execute(query)
        return [dict(row) for row in cursor.fetchmany(100)]
