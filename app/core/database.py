
from datetime import datetime
import json
import sqlite3
import time
import uuid
from pathlib import Path

from app.core.config import DATABASE_NAME

BASE_DIR = Path(__file__).resolve().parents[2]
DB_PATH = BASE_DIR / DATABASE_NAME


def get_connection():
    conn = sqlite3.connect(str(DB_PATH), timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    with get_connection() as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts REAL,
                task_type TEXT,
                model TEXT,
                success INTEGER,
                latency_ms REAL,
                prompt_tokens INTEGER,
                completion_tokens INTEGER,
                cost REAL,
                error TEXT
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS response_cache (
                cache_key TEXT PRIMARY KEY,
                response TEXT NOT NULL,
                task_type TEXT,
                model TEXT,
                prompt_tokens INTEGER DEFAULT 0,
                completion_tokens INTEGER DEFAULT 0,
                cost REAL DEFAULT 0,
                created_at REAL
            )
        """)

        # Existing request-table migrations.
        columns = {
            row["name"]
            for row in conn.execute(
                "PRAGMA table_info(requests)"
            ).fetchall()
        }

        migrations = {
            "api_key": "TEXT DEFAULT 'local-dev'",
            "cached": "INTEGER DEFAULT 0"
        }

        for column, definition in migrations.items():
            if column not in columns:
                conn.execute(
                    f"ALTER TABLE requests ADD COLUMN "
                    f"{column} {definition}"
                )

        # Conversation storage.
        conn.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL
            )
        """)

        # Messages belonging to conversations.
        conn.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                model TEXT,
                metadata TEXT,
                created_at REAL NOT NULL,

                FOREIGN KEY (conversation_id)
                REFERENCES conversations(id)
                ON DELETE CASCADE
            )
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_messages_conversation
            ON messages(conversation_id, created_at)
        """)

        conn.commit()


# =========================================
# REQUEST ANALYTICS
# =========================================

def log_request(
    task_type,
    model,
    success,
    latency_ms,
    prompt_tokens=0,
    completion_tokens=0,
    cost=0.0,
    error=None,
    cached=0
):
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO requests (
                ts, task_type, model, success,
                latency_ms, prompt_tokens,
                completion_tokens, cost, error, cached
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            time.time(),
            task_type,
            model,
            int(success),
            latency_ms,
            prompt_tokens,
            completion_tokens,
            cost,
            error,
            int(cached)
        ))


def get_daily_spend():
    today_start = datetime.now().replace(
        hour=0,
        minute=0,
        second=0,
        microsecond=0
    ).timestamp()

    with get_connection() as conn:
        row = conn.execute("""
            SELECT COALESCE(SUM(cost), 0) AS total
            FROM requests
            WHERE ts >= ?
            AND success = 1
            AND cached = 0
        """, (today_start,)).fetchone()

        return round(row["total"], 8)


def get_stats():
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT
                model,
                COUNT(*) AS requests,
                SUM(success) AS successes,
                AVG(latency_ms) AS avg_latency_ms,
                SUM(cost) AS total_cost
            FROM requests
            GROUP BY model
            ORDER BY requests DESC
        """).fetchall()

        return [
            {
                "model": row["model"],
                "requests": row["requests"],
                "successes": row["successes"] or 0,
                "avg_latency_ms": round(
                    row["avg_latency_ms"] or 0, 2
                ),
                "total_cost": round(
                    row["total_cost"] or 0, 6
                )
            }
            for row in rows
        ]


def get_cached_response(cache_key):
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT * FROM response_cache
            WHERE cache_key = ?
            """,
            (cache_key,)
        ).fetchone()

        return dict(row) if row else None


def save_cached_response(
    cache_key,
    response,
    task_type,
    model,
    prompt_tokens,
    completion_tokens,
    cost
):
    with get_connection() as conn:
        conn.execute("""
            INSERT OR REPLACE INTO response_cache (
                cache_key, response, task_type, model,
                prompt_tokens, completion_tokens, cost, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            cache_key,
            response,
            task_type,
            model,
            prompt_tokens,
            completion_tokens,
            cost,
            time.time()
        ))


def get_overall_stats():
    with get_connection() as conn:
        row = conn.execute("""
            SELECT
                COUNT(*) AS total_requests,
                SUM(success) AS successful_requests,
                SUM(CASE WHEN success = 0 THEN 1 ELSE 0 END)
                    AS failed_requests,
                SUM(CASE WHEN cached = 1 THEN 1 ELSE 0 END)
                    AS cache_hits,
                AVG(
                    CASE WHEN cached = 0
                    THEN latency_ms END
                ) AS avg_latency_ms,
                SUM(
                    CASE WHEN success = 1 AND cached = 0
                    THEN prompt_tokens ELSE 0 END
                ) AS prompt_tokens,
                SUM(
                    CASE WHEN success = 1 AND cached = 0
                    THEN completion_tokens ELSE 0 END
                ) AS completion_tokens,
                SUM(cost) AS total_cost
            FROM requests
        """).fetchone()

        total_requests = row["total_requests"] or 0
        cache_hits = row["cache_hits"] or 0

        cache_hit_rate = (
            cache_hits / total_requests * 100
            if total_requests > 0 else 0
        )

        prompt_tokens = row["prompt_tokens"] or 0
        completion_tokens = row["completion_tokens"] or 0

        return {
            "total_requests": total_requests,
            "successful_requests": row["successful_requests"] or 0,
            "failed_requests": row["failed_requests"] or 0,
            "cache_hits": cache_hits,
            "cache_hit_rate": round(cache_hit_rate, 2),
            "cache_hit_rate_percent": round(cache_hit_rate, 2),
            "avg_latency_ms": round(
                row["avg_latency_ms"] or 0, 2
            ),
            "average_latency_ms": round(
                row["avg_latency_ms"] or 0, 2
            ),
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": prompt_tokens + completion_tokens,
            "total_cost": round(row["total_cost"] or 0, 8),
            "total_simulated_cost": round(
                row["total_cost"] or 0, 8
            )
        }


# =========================================
# CONVERSATION MANAGEMENT
# =========================================

def create_conversation(title="New Conversation"):
    conversation_id = str(uuid.uuid4())
    now = time.time()

    with get_connection() as conn:
        conn.execute("""
            INSERT INTO conversations (
                id, title, created_at, updated_at
            )
            VALUES (?, ?, ?, ?)
        """, (
            conversation_id,
            title,
            now,
            now
        ))

    return {
        "id": conversation_id,
        "title": title,
        "created_at": now,
        "updated_at": now
    }


def conversation_exists(conversation_id):
    with get_connection() as conn:
        row = conn.execute("""
            SELECT id FROM conversations
            WHERE id = ?
        """, (conversation_id,)).fetchone()

        return row is not None


def add_message(
    conversation_id,
    role,
    content,
    model=None,
    metadata=None
):
    now = time.time()

    with get_connection() as conn:
        conversation = conn.execute("""
            SELECT id, title FROM conversations
            WHERE id = ?
        """, (conversation_id,)).fetchone()

        if not conversation:
            return None

        conn.execute("""
            INSERT INTO messages (
                conversation_id, role, content,
                model, metadata, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            conversation_id,
            role,
            content,
            model,
            json.dumps(metadata or {}),
            now
        ))

        # Set the title from the first user message.
        if role == "user" and conversation["title"] == "New Conversation":
            title = content.strip().replace("\n", " ")
            if len(title) > 55:
                title = title[:55].rstrip() + "..."

            conn.execute("""
                UPDATE conversations
                SET title = ?, updated_at = ?
                WHERE id = ?
            """, (title or "New Conversation", now, conversation_id))
        else:
            conn.execute("""
                UPDATE conversations
                SET updated_at = ?
                WHERE id = ?
            """, (now, conversation_id))

        return True


def get_conversations():
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT
                c.id,
                c.title,
                c.created_at,
                c.updated_at,
                COUNT(m.id) AS message_count
            FROM conversations c
            LEFT JOIN messages m
                ON c.id = m.conversation_id
            GROUP BY c.id
            ORDER BY c.updated_at DESC
        """).fetchall()

        return [dict(row) for row in rows]


def get_conversation(conversation_id):
    with get_connection() as conn:
        conversation = conn.execute("""
            SELECT *
            FROM conversations
            WHERE id = ?
        """, (conversation_id,)).fetchone()

        if not conversation:
            return None

        messages = conn.execute("""
            SELECT
                id,
                conversation_id,
                role,
                content,
                model,
                metadata,
                created_at
            FROM messages
            WHERE conversation_id = ?
            ORDER BY created_at ASC, id ASC
        """, (conversation_id,)).fetchall()

        result = dict(conversation)
        result["messages"] = []

        for message in messages:
            item = dict(message)
            item["metadata"] = json.loads(
                item["metadata"] or "{}"
            )
            result["messages"].append(item)

        return result


def delete_conversation(conversation_id):
    with get_connection() as conn:
        cursor = conn.execute("""
            DELETE FROM conversations
            WHERE id = ?
        """, (conversation_id,))

        return cursor.rowcount > 0

def get_model_routing_metrics():
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT
                model,
                task_type,
                COUNT(*) AS total_requests,
                SUM(success) AS successful_requests,
                AVG(
                    CASE WHEN success = 1
                    THEN latency_ms END
                ) AS avg_latency_ms,
                AVG(
                    CASE WHEN success = 1
                    THEN cost END
                ) AS avg_cost
            FROM requests
            WHERE model IS NOT NULL AND cached = 0
            GROUP BY model, task_type
        """).fetchall()

        metrics = {}

        for row in rows:
            model = row["model"]
            task_type = row["task_type"]

            if model not in metrics:
                metrics[model] = {}

            total = row["total_requests"] or 0
            successful = row["successful_requests"] or 0

            metrics[model][task_type] = {
                "requests": total,
                "successes": successful,
                "success_rate": (
                    successful / total if total else 0
                ),
                "avg_latency_ms": (
                    row["avg_latency_ms"] or 0
                ),
                "avg_cost": row["avg_cost"] or 0
            }

        return metrics
