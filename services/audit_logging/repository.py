# Service 5 - Security Audit Logging: database access for the logs table
# Omar Tabsh - 202400798
#
# Immutability: there is no update method, the API has no update route, and a
# database trigger rejects any UPDATE on the logs table, even from a SQL tool.
#
# logs.user_id refers to users.user_id (Users service). The relationship is shown
# in the schema but deliberately NOT enforced with a FOREIGN KEY constraint:
#   - an enforced key would block deleting any user who has logs, or (with CASCADE)
#     erase that user's audit trail, and
#   - failed logins with an unknown username have no user (user_id is NULL).

from datetime import date as calendar_date, datetime, timedelta, timezone

from common.audit_events import LOG_SEVERITIES
from common.database import connect


class AuditLogRepository:

    COLUMNS = ("log_id", "user_id", "action", "description", "timestamp", "severity", "related_service")

    def __init__(self, db_path):
        self.db_path = db_path
        self.on_created = None    # optional callback(record), used by the Sprint II metrics

    def _connect(self):
        return connect(self.db_path)

    def create_table(self):
        severities = ", ".join(f"'{severity}'" for severity in LOG_SEVERITIES)
        with self._connect() as conn:
            conn.execute(f"""
                CREATE TABLE IF NOT EXISTS logs (
                    log_id          INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id         INTEGER,           -- logical reference to users.user_id
                    action          TEXT NOT NULL,
                    description     TEXT NOT NULL,
                    timestamp       TEXT NOT NULL,     -- UTC, 'YYYY-MM-DD HH:MM:SS'
                    severity        TEXT NOT NULL CHECK (severity IN ({severities})),
                    related_service TEXT NOT NULL
                )""")
            conn.execute("""
                CREATE TRIGGER IF NOT EXISTS logs_are_immutable
                BEFORE UPDATE ON logs
                BEGIN
                    SELECT RAISE(ABORT, 'Audit log records are immutable and cannot be modified');
                END""")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_logs_user_id ON logs (user_id)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_logs_timestamp ON logs (timestamp)")

    def _to_dict(self, row):
        return {column: row[column] for column in self.COLUMNS} if row else None

    def add(self, entry):
        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        with self._connect() as conn:
            new_id = conn.execute(
                "INSERT INTO logs (user_id, action, description, timestamp, severity, related_service) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (entry["user_id"], entry["action"], entry["description"], timestamp,
                 entry["severity"], entry["related_service"])).lastrowid
        record = self.get_by_id(new_id)
        if self.on_created:
            self.on_created(record)
        return record

    def get_all(self):
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM logs ORDER BY log_id DESC").fetchall()
        return [self._to_dict(row) for row in rows]

    def get_by_id(self, log_id):
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM logs WHERE log_id = ?", (log_id,)).fetchone()
        return self._to_dict(row)

    def get_by_user(self, user_id):
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM logs WHERE user_id = ? ORDER BY log_id DESC",
                                (user_id,)).fetchall()
        return [self._to_dict(row) for row in rows]

    def search(self, user_id=None, date=None, date_from=None, date_to=None,
               action=None, severity=None, related_service=None):
        conditions, params = [], []
        for column, value in (("user_id", user_id), ("action", action),
                              ("severity", severity), ("related_service", related_service)):
            if value is not None:
                conditions.append(f"{column} = ?")
                params.append(value)
        # Sprint II optimization: compare the timestamp column with a half-open range instead of
        # substr(timestamp, 1, 10). Timestamps are 'YYYY-MM-DD HH:MM:SS', so both select the same
        # rows, but only the range form lets SQLite use idx_logs_timestamp instead of a full scan.
        if date:
            conditions.append("timestamp >= ? AND timestamp < ?")
            params.extend([f"{date} 00:00:00", f"{_next_day(date)} 00:00:00"])
        if date_from:
            conditions.append("timestamp >= ?")
            params.append(f"{date_from} 00:00:00")
        if date_to:
            conditions.append("timestamp < ?")
            params.append(f"{_next_day(date_to)} 00:00:00")

        query = "SELECT * FROM logs"
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        query += " ORDER BY log_id DESC"
        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()
        return [self._to_dict(row) for row in rows]

    def delete(self, log_id):
        with self._connect() as conn:
            deleted = conn.execute("DELETE FROM logs WHERE log_id = ?", (log_id,)).rowcount
        return deleted > 0

    def count(self):
        with self._connect() as conn:
            return conn.execute("SELECT COUNT(*) FROM logs").fetchone()[0]


def _next_day(day):
    return (calendar_date.fromisoformat(day) + timedelta(days=1)).isoformat()
