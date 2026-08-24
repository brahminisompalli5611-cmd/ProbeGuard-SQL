import sqlite3
from pathlib import Path


DB_PATH = Path(__file__).resolve().parent / "demo.db"


def setup_database() -> None:
    with sqlite3.connect(DB_PATH) as connection:
        connection.execute("DROP TABLE IF EXISTS customers")
        connection.execute("""
            CREATE TABLE customers (
                customer_id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                email TEXT NOT NULL,
                account_type TEXT NOT NULL CHECK(account_type IN ('TEST', 'PRODUCTION')),
                status TEXT NOT NULL CHECK(status IN ('ACTIVE', 'INACTIVE', 'ARCHIVED')),
                created_at TEXT NOT NULL
            )
        """)
        connection.executemany(
            "INSERT INTO customers VALUES (?, ?, ?, ?, ?, ?)",
            [
                (1, "Arun", "arun@example.com", "PRODUCTION", "ACTIVE", "2025-05-10"),
                (2, "Test User 1", "test1@example.com", "TEST", "INACTIVE", "2023-01-10"),
                (3, "Test User 2", "test2@example.com", "TEST", "INACTIVE", "2023-04-15"),
                (4, "Test User 3", "test3@example.com", "TEST", "ACTIVE", "2025-02-01"),
                (5, "Meera", "meera@example.com", "PRODUCTION", "INACTIVE", "2022-09-20"),
            ],
        )
    print(f"Demo database created: {DB_PATH}")


if __name__ == "__main__":
    setup_database()

