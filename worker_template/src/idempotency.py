import sqlite3
import os
import logging
import time

logger = logging.getLogger(__name__)

# Default to ../state.db relative to this file, or use ENV
DEFAULT_DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "state.db")
DB_PATH = os.getenv("DB_PATH", DEFAULT_DB_PATH)

class IdempotencyCache:
    def __init__(self, db_path: str = None):
        self.db_path = db_path or DB_PATH
        # Ensure directory exists
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        self._init_db()

    def _init_db(self):
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS processed_messages (
                        message_id TEXT PRIMARY KEY,
                        processed_at REAL
                    )
                """)
                # Cleanup old records (keep last 7 days)
                conn.execute("DELETE FROM processed_messages WHERE processed_at < ?", (time.time() - 7*24*3600,))
        except Exception as e:
            logger.error(f"Failed to init state.db at {self.db_path}: {e}")

    def check_and_add(self, message_id: int) -> bool:
        """
        Returns True if message is NEW (not processed).
        Adds it to DB immediately.
        """
        cid = str(message_id)
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT 1 FROM processed_messages WHERE message_id = ?", (cid,))
                if cursor.fetchone():
                    return False # Already exists
                
                cursor.execute("INSERT INTO processed_messages (message_id, processed_at) VALUES (?, ?)", (cid, time.time()))
                return True
        except sqlite3.IntegrityError:
            return False
        except Exception as e:
            logger.error(f"DB Error checking idempotency: {e}")
            return True
