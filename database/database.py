import sqlite3
import os
from contextlib import contextmanager

class DatabaseManager:
    def __init__(self, database_path):
        self.database_path = database_path

    @contextmanager
    def connect(self):
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def initialize(self):
        directory = os.path.dirname(self.database_path)
        if directory:
            os.makedirs(directory, exist_ok=True)
        schema_path = os.path.join(os.path.dirname(__file__), "schema.sql")
        with self.connect() as connection:
            connection.executescript(open(schema_path, "r", encoding="utf-8").read())

    def migrate_accounts(self):
        with self.connect() as connection:
            account_columns = {
                row["name"] for row in connection.execute("PRAGMA table_info(user_accounts)")
            }
            if "is_active" not in account_columns:
                connection.execute(
                    """ALTER TABLE user_accounts ADD COLUMN is_active INTEGER NOT NULL
                       DEFAULT 1 CHECK(is_active IN (0,1))"""
                )
            connection.execute("""
                INSERT INTO user_accounts(username,email,password_hash,role,administrator_id)
                SELECT a.username,a.email,a.password_hash,'administrator',a.id
                FROM administrators a
                WHERE NOT EXISTS (
                    SELECT 1 FROM user_accounts u
                    WHERE u.administrator_id=a.id OR u.username=a.username
                )
            """)
