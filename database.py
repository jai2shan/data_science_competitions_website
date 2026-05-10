"""
database.py — All database operations for the competition platform.

Uses Python's built-in sqlite3 module, so no extra installation needed.
The database is a single file: platform.db
"""

import sqlite3
from datetime import date

DB_FILE = "platform.db"


def get_connection():
    """Open a connection to the SQLite database and return rows as dictionaries."""
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row  # Lets us access columns by name: row['username']
    return conn


def init_db():
    """Create all tables if they don't already exist. Safe to call on every startup."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            username        TEXT    UNIQUE NOT NULL,
            email           TEXT    UNIQUE NOT NULL,
            password_hash   TEXT    NOT NULL,
            is_admin        INTEGER DEFAULT 0,
            created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS competitions (
            id                      INTEGER PRIMARY KEY AUTOINCREMENT,
            title                   TEXT    NOT NULL,
            description             TEXT,
            start_date              DATE,
            end_date                DATE,
            metric                  TEXT    NOT NULL,
            higher_is_better        INTEGER DEFAULT 1,
            max_submissions_per_day INTEGER DEFAULT 3,
            is_active               INTEGER DEFAULT 1,
            created_at              TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        -- Each row is one file submission by a user for a competition
        CREATE TABLE IF NOT EXISTS submissions (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id         INTEGER NOT NULL,
            competition_id  INTEGER NOT NULL,
            filename        TEXT    NOT NULL,
            score           REAL,
            submitted_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id)        REFERENCES users(id),
            FOREIGN KEY (competition_id) REFERENCES competitions(id)
        );
    """)

    conn.commit()
    conn.close()


# ── User functions ──────────────────────────────────────────────────────────

def create_user(username, email, password_hash, is_admin=0):
    conn = get_connection()
    conn.execute(
        "INSERT INTO users (username, email, password_hash, is_admin) VALUES (?, ?, ?, ?)",
        (username, email, password_hash, is_admin)
    )
    conn.commit()
    conn.close()


def get_user_by_username(username):
    conn = get_connection()
    user = conn.execute(
        "SELECT * FROM users WHERE username = ?", (username,)
    ).fetchone()
    conn.close()
    return user


def get_user_by_id(user_id):
    conn = get_connection()
    user = conn.execute(
        "SELECT * FROM users WHERE id = ?", (user_id,)
    ).fetchone()
    conn.close()
    return user


# ── Competition functions ───────────────────────────────────────────────────

def create_competition(title, description, start_date, end_date, metric, higher_is_better, max_submissions_per_day):
    conn = get_connection()
    cursor = conn.execute(
        """INSERT INTO competitions
           (title, description, start_date, end_date, metric, higher_is_better, max_submissions_per_day)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (title, description, start_date, end_date, metric, higher_is_better, max_submissions_per_day)
    )
    comp_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return comp_id


def get_all_competitions():
    conn = get_connection()
    comps = conn.execute(
        "SELECT * FROM competitions ORDER BY created_at DESC"
    ).fetchall()
    conn.close()
    return comps


def get_competition(comp_id):
    conn = get_connection()
    comp = conn.execute(
        "SELECT * FROM competitions WHERE id = ?", (comp_id,)
    ).fetchone()
    conn.close()
    return comp


def toggle_competition_active(comp_id):
    conn = get_connection()
    conn.execute(
        "UPDATE competitions SET is_active = 1 - is_active WHERE id = ?", (comp_id,)
    )
    conn.commit()
    conn.close()


# ── Submission functions ────────────────────────────────────────────────────

def save_submission(user_id, competition_id, filename, score):
    conn = get_connection()
    conn.execute(
        "INSERT INTO submissions (user_id, competition_id, filename, score) VALUES (?, ?, ?, ?)",
        (user_id, competition_id, filename, score)
    )
    conn.commit()
    conn.close()


def get_user_submissions(user_id, competition_id):
    """Return all submissions by a user for a competition, newest first."""
    conn = get_connection()
    rows = conn.execute(
        """SELECT * FROM submissions
           WHERE user_id = ? AND competition_id = ?
           ORDER BY submitted_at DESC""",
        (user_id, competition_id)
    ).fetchall()
    conn.close()
    return rows


def get_submissions_today(user_id, competition_id):
    """Count how many submissions the user has made today for this competition."""
    conn = get_connection()
    count = conn.execute(
        """SELECT COUNT(*) FROM submissions
           WHERE user_id = ?
             AND competition_id = ?
             AND DATE(submitted_at) = DATE('now')""",
        (user_id, competition_id)
    ).fetchone()[0]
    conn.close()
    return count


# ── Leaderboard ─────────────────────────────────────────────────────────────

def get_leaderboard(competition_id):
    """
    Return the best score per user for a competition.
    Also fetches whether higher or lower is better so the caller can sort correctly.
    The SQL picks the best score per user: MAX for higher-is-better, MIN for lower-is-better.
    """
    conn = get_connection()

    comp = conn.execute(
        "SELECT higher_is_better FROM competitions WHERE id = ?", (competition_id,)
    ).fetchone()

    if comp is None:
        conn.close()
        return []

    if comp["higher_is_better"]:
        agg = "MAX(s.score)"
    else:
        agg = "MIN(s.score)"

    rows = conn.execute(
        f"""SELECT
                u.username,
                {agg}          AS best_score,
                COUNT(s.id)    AS total_submissions,
                MAX(s.submitted_at) AS last_submission
            FROM submissions s
            JOIN users u ON u.id = s.user_id
            WHERE s.competition_id = ?
            GROUP BY s.user_id
            ORDER BY best_score {"DESC" if comp["higher_is_better"] else "ASC"}""",
        (competition_id,)
    ).fetchall()

    conn.close()
    return rows
