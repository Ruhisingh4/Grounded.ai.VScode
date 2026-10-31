from datetime import datetime
from typing import Any, Dict, List
import sqlite3

class AuditLog:
    """Class to manage audit logging for compliance tracking."""

    def __init__(self, db_path: str):
        """Initialize the AuditLog with a database connection."""
        self.connection = sqlite3.connect(db_path)
        self.create_audit_table()

    def create_audit_table(self):
        """Create the audit log table if it doesn't exist."""
        with self.connection:
            self.connection.execute("""
                CREATE TABLE IF NOT EXISTS audit_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    action TEXT NOT NULL,
                    document_id INTEGER,
                    chunk_id INTEGER,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    details TEXT,
                    FOREIGN KEY (document_id) REFERENCES documents(id),
                    FOREIGN KEY (chunk_id) REFERENCES chunks(id)
                )
            """)

    def log_event(self, action: str, document_id: int = None, chunk_id: int = None, details: str = ""):
        """Log an audit event."""
        with self.connection:
            self.connection.execute("""
                INSERT INTO audit_log (action, document_id, chunk_id, details)
                VALUES (?, ?, ?, ?)
            """, (action, document_id, chunk_id, details))

    def get_audit_logs(self) -> List[Dict[str, Any]]:
        """Retrieve all audit logs."""
        cursor = self.connection.cursor()
        cursor.execute("SELECT * FROM audit_log ORDER BY timestamp DESC")
        columns = [column[0] for column in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]

    def close(self):
        """Close the database connection."""
        self.connection.close()