import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), "bot_data.db")

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Teams table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS teams (
        team_id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        first_half_only BOOLEAN DEFAULT 0
    )
    """)
    
    # Alerts table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS alerts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        fixture_id INTEGER,
        team_id INTEGER,
        team_name TEXT,
        selection_type TEXT, -- H1 or Full
        timestamp DATETIME,
        score_at_alert TEXT,
        goals_at_alert INTEGER,
        odds REAL,
        outcome TEXT DEFAULT 'Pending' -- Pending, Win, Loss
    )
    """)

    # Active Fixtures table (Queue for monitoring)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS active_fixtures (
        fixture_id INTEGER PRIMARY KEY,
        team_id INTEGER,
        team_name TEXT,
        selection_type TEXT, -- H1 or Full
        added_at DATETIME
    )
    """)
    
    conn.commit()
    conn.close()

def add_team(team_id, name, h1=False):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("INSERT OR REPLACE INTO teams (team_id, name, first_half_only) VALUES (?, ?, ?)", (team_id, name, h1))
    conn.commit()
    conn.close()

def remove_team(team_id):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM teams WHERE team_id = ?", (team_id,))
    conn.commit()
    conn.close()

def get_teams():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT team_id, name, first_half_only FROM teams")
    teams = cursor.fetchall()
    conn.close()
    return teams

def add_alert(fixture_id, team_id, team_name, selection_type, score, goals, odds):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
    INSERT INTO alerts (fixture_id, team_id, team_name, selection_type, timestamp, score_at_alert, goals_at_alert, odds)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (fixture_id, team_id, team_name, selection_type, datetime.now(), score, goals, odds))
    conn.commit()
    conn.close()

def get_pending_alert(fixture_id):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT selection_type, goals_at_alert FROM alerts WHERE fixture_id = ? AND outcome = 'Pending'", (fixture_id,))
    alert = cursor.fetchone()
    conn.close()
    return alert

def update_alert_outcome(fixture_id, outcome):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("UPDATE alerts SET outcome = ? WHERE fixture_id = ? AND outcome = 'Pending'", (outcome, fixture_id))
    conn.commit()
    conn.close()

def get_history(limit=20):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT team_name, timestamp, score_at_alert, odds, outcome FROM alerts ORDER BY timestamp DESC LIMIT ?", (limit,))
    history = cursor.fetchall()
    conn.close()
    return history

# --- Active Fixtures Management ---

def add_active_fixture(fixture_id, team_id, team_name, selection_type):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
    INSERT OR IGNORE INTO active_fixtures (fixture_id, team_id, team_name, selection_type, added_at)
    VALUES (?, ?, ?, ?, ?)
    """, (fixture_id, team_id, team_name, selection_type, datetime.now()))
    conn.commit()
    conn.close()

def remove_active_fixture(fixture_id):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM active_fixtures WHERE fixture_id = ?", (fixture_id,))
    conn.commit()
    conn.close()

def get_active_fixtures():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT fixture_id, team_id, team_name, selection_type FROM active_fixtures")
    fixtures = cursor.fetchall()
    conn.close()
    return fixtures

if __name__ == "__main__":
    init_db()
