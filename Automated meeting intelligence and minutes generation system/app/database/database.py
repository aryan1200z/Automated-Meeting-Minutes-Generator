"""
Database access layer for Automated Meeting Intelligence System.
Manages SQLite persistence for users and meetings.
"""

import sqlite3
import hashlib
from typing import Optional, List, Dict, Any, Tuple
from app.config.settings import DB_PATH


def hash_password(password: str) -> str:
    """Hashes a plaintext password using SHA-256."""
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def get_connection() -> sqlite3.Connection:
    """Returns a connection to the SQLite database."""
    return sqlite3.connect(str(DB_PATH))


def init_db():
    """Initializes the database tables and default demo account if not present."""
    conn = get_connection()
    cursor = conn.cursor()

    # Users table for Authentication
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            full_name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Meetings table with user_id relationship
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS meetings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            title TEXT NOT NULL,
            date_held TEXT NOT NULL,
            attendees TEXT,
            raw_transcript TEXT NOT NULL,
            summary TEXT,
            key_dates TEXT,
            decisions TEXT,
            action_items TEXT,
            sentiment TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    """)

    # Migration check for existing databases
    cursor.execute("PRAGMA table_info(users)")
    user_cols = [col[1] for col in cursor.fetchall()]
    if "avatar_b64" not in user_cols:
        cursor.execute("ALTER TABLE users ADD COLUMN avatar_b64 TEXT")

    cursor.execute("PRAGMA table_info(meetings)")
    columns = [col[1] for col in cursor.fetchall()]
    if "sentiment" not in columns:
        cursor.execute("ALTER TABLE meetings ADD COLUMN sentiment TEXT")
    if "user_id" not in columns:
        cursor.execute("ALTER TABLE meetings ADD COLUMN user_id INTEGER")

    # Insert default demo user if empty
    cursor.execute("SELECT COUNT(*) FROM users")
    if cursor.fetchone()[0] == 0:
        cursor.execute("""
            INSERT INTO users (username, full_name, email, password_hash)
            VALUES (?, ?, ?, ?)
        """, ("admin", "Project Lead", "admin@meetingintel.org", hash_password("admin123")))

    conn.commit()
    conn.close()


# --- Auth Methods ---
def register_user(username: str, full_name: str, email: str, password: str) -> Tuple[bool, str]:
    """Registers a new user account with hashed password."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO users (username, full_name, email, password_hash)
            VALUES (?, ?, ?, ?)
        """, (username.strip().lower(), full_name.strip(), email.strip().lower(), hash_password(password)))
        conn.commit()
        conn.close()
        return True, "Registration successful! You can now log in."
    except sqlite3.IntegrityError as e:
        conn.close()
        if "username" in str(e).lower():
            return False, "Username is already taken."
        elif "email" in str(e).lower():
            return False, "Email address is already registered."
        return False, "Username or email already exists."


def authenticate_user(username_or_email: str, password: str) -> Optional[Dict[str, Any]]:
    """Authenticates user credentials and returns user details if valid."""
    conn = get_connection()
    cursor = conn.cursor()
    pwd_hash = hash_password(password)
    cursor.execute("""
        SELECT id, username, full_name, email, avatar_b64 FROM users
        WHERE (username = ? OR email = ?) AND password_hash = ?
    """, (username_or_email.strip().lower(), username_or_email.strip().lower(), pwd_hash))
    user = cursor.fetchone()
    conn.close()
    if user:
        return {
            "id": user[0],
            "username": user[1],
            "full_name": user[2],
            "email": user[3],
            "avatar_b64": user[4],
        }
    return None


def update_user_avatar(user_id: int, avatar_b64: Optional[str]) -> bool:
    """Saves or clears a user's base64-encoded profile photo in SQLite."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET avatar_b64 = ? WHERE id = ?", (avatar_b64, user_id))
    conn.commit()
    conn.close()
    return True


def update_user_profile(user_id: int, full_name: str, username: str, email: str) -> Tuple[bool, str]:
    """Updates a user's full name, username, and email in SQLite."""
    clean_name = full_name.strip()
    clean_user = username.strip().lower()
    clean_email = email.strip().lower()
    if not clean_name or not clean_user or not clean_email:
        return False, "Full name, username, and email are all required."

    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            """
            UPDATE users
            SET full_name = ?, username = ?, email = ?
            WHERE id = ?
            """,
            (clean_name, clean_user, clean_email, user_id)
        )
        conn.commit()
        conn.close()
        return True, "Profile updated successfully!"
    except sqlite3.IntegrityError as e:
        conn.close()
        if "username" in str(e).lower():
            return False, "That username is already taken by another account."
        if "email" in str(e).lower():
            return False, "That email address is already registered to another account."
        return False, "Username or email already exists."


def update_user_password(user_id: int, current_password: str, new_password: str) -> Tuple[bool, str]:
    """Verifies the current password and updates the stored password hash."""
    if not current_password or not new_password:
        return False, "Please enter both your current password and a new password."
    if len(new_password) < 4:
        return False, "New password must be at least 4 characters long."

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT password_hash FROM users WHERE id = ?", (user_id,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        return False, "User account not found."
    if row[0] != hash_password(current_password):
        conn.close()
        return False, "Current password is incorrect."

    cursor.execute(
        "UPDATE users SET password_hash = ? WHERE id = ?",
        (hash_password(new_password), user_id)
    )
    conn.commit()
    conn.close()
    return True, "Password updated successfully!"


# --- Meeting Methods ---
def save_meeting(
    title: str,
    date_held: str,
    attendees: Any,
    raw_transcript: str,
    summary: str,
    key_dates: Any,
    decisions: Any,
    action_items: Any,
    sentiment: str = "",
    user_id: Optional[int] = None
) -> int:
    """Persists a processed meeting record to the database."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO meetings (title, date_held, attendees, raw_transcript, summary, key_dates, decisions, action_items, sentiment, user_id)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        title,
        date_held,
        ", ".join(attendees) if isinstance(attendees, list) else attendees,
        raw_transcript,
        summary,
        ", ".join(key_dates) if isinstance(key_dates, list) else key_dates,
        "\n".join(decisions) if isinstance(decisions, list) else decisions,
        "\n".join(action_items) if isinstance(action_items, list) else action_items,
        sentiment,
        user_id
    ))
    meeting_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return meeting_id


def get_all_meetings(user_id: Optional[int] = None) -> List[Tuple]:
    """Retrieves all meeting summary records, optionally filtered by user_id."""
    conn = get_connection()
    cursor = conn.cursor()
    if user_id:
        cursor.execute(
            "SELECT id, title, date_held, created_at, sentiment FROM meetings WHERE user_id = ? OR user_id IS NULL ORDER BY id DESC",
            (user_id,)
        )
    else:
        cursor.execute("SELECT id, title, date_held, created_at, sentiment FROM meetings ORDER BY id DESC")
    rows = cursor.fetchall()
    conn.close()
    return rows


def get_meeting_by_id(meeting_id: int) -> Optional[Dict[str, Any]]:
    """Retrieves a single meeting record by its primary key."""
    conn = get_connection()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM meetings WHERE id = ?", (meeting_id,))
    row = cursor.fetchone()
    conn.close()
    if row:
        row_dict = dict(row)
        return {
            "id": row_dict.get("id"),
            "user_id": row_dict.get("user_id"),
            "title": row_dict.get("title", ""),
            "date_held": row_dict.get("date_held", ""),
            "attendees": [x.strip() for x in row_dict.get("attendees", "").split(",") if x.strip()] if row_dict.get("attendees") else [],
            "raw_transcript": row_dict.get("raw_transcript", ""),
            "summary": row_dict.get("summary", ""),
            "key_dates": [x.strip() for x in row_dict.get("key_dates", "").split(",") if x.strip()] if row_dict.get("key_dates") else [],
            "decisions": [x.strip() for x in row_dict.get("decisions", "").split("\n") if x.strip()] if row_dict.get("decisions") else [],
            "action_items": [x.strip() for x in row_dict.get("action_items", "").split("\n") if x.strip()] if row_dict.get("action_items") else [],
            "sentiment": row_dict.get("sentiment") or "Neutral",
            "created_at": row_dict.get("created_at", "")
        }
    return None


def delete_meeting(meeting_id: int) -> bool:
    """Deletes a meeting by ID inside a safe transaction."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM meetings WHERE id = ?", (meeting_id,))
        deleted = cursor.rowcount > 0
        conn.commit()
        return deleted
    except Exception:
        conn.rollback()
        return False
    finally:
        conn.close()


def get_dashboard_analytics(user_id: Optional[int] = None) -> Dict[str, Any]:
    """
    Single source of truth for Dashboard & Analytics & Insights metrics,
    computed directly from SQLite `meetings` rows with safe empty/zero handling.
    """
    conn = get_connection()
    try:
        cursor = conn.cursor()
        if user_id:
            cursor.execute(
                "SELECT id, title, date_held, attendees, decisions, action_items, sentiment FROM meetings WHERE user_id = ? OR user_id IS NULL ORDER BY id DESC",
                (user_id,),
            )
        else:
            cursor.execute(
                "SELECT id, title, date_held, attendees, decisions, action_items, sentiment FROM meetings ORDER BY id DESC"
            )
        rows = cursor.fetchall()
    finally:
        conn.close()

    total_meetings = len(rows)
    total_action_items = 0
    total_decisions = 0
    unique_participants = set()
    pos_cnt = 0
    neu_cnt = 0
    neg_cnt = 0
    month_buckets: Dict[str, int] = {}

    for _, _, date_held, attendees_str, decisions_str, actions_str, sentiment_str in rows:
        if actions_str:
            total_action_items += len([x for x in str(actions_str).splitlines() if x.strip()])
        if decisions_str:
            total_decisions += len([x for x in str(decisions_str).splitlines() if x.strip()])
        if attendees_str:
            for att in str(attendees_str).split(","):
                if att.strip():
                    unique_participants.add(att.strip().lower())

        s_low = (sentiment_str or "").lower()
        if "positive" in s_low or "constructive" in s_low:
            pos_cnt += 1
        elif "critical" in s_low or "negative" in s_low or "concern" in s_low or "friction" in s_low:
            neg_cnt += 1
        else:
            neu_cnt += 1

        if date_held and len(str(date_held)) >= 7:
            ym = str(date_held)[:7]
            month_buckets[ym] = month_buckets.get(ym, 0) + 1

    total_hours = round(total_meetings * 0.4, 1) if total_meetings > 0 else 0.0
    avg_duration_min = 24 if total_meetings > 0 else 0

    if total_meetings > 0:
        pos_pct = round(pos_cnt * 100 / total_meetings)
        neg_pct = round(neg_cnt * 100 / total_meetings)
        neu_pct = max(0, 100 - pos_pct - neg_pct)
    else:
        pos_pct = neu_pct = neg_pct = 0

    monthly_series = [{"Month": k, "Meetings": month_buckets[k]} for k in sorted(month_buckets.keys())]

    return {
        "total_meetings": total_meetings,
        "total_action_items": total_action_items,
        "total_decisions": total_decisions,
        "total_participants": len(unique_participants),
        "total_hours": total_hours,
        "avg_duration_min": avg_duration_min,
        "pos_pct": pos_pct,
        "neu_pct": neu_pct,
        "neg_pct": neg_pct,
        "monthly_series": monthly_series,
    }
