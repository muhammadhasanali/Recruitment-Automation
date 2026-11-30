"""SQLite storage. Three tables: jobs, candidates, events (activity log)."""
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone

from .config import DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  title TEXT NOT NULL,
  keywords TEXT NOT NULL DEFAULT '',        -- comma separated, matched against email subject
  required_skills TEXT NOT NULL DEFAULT '', -- comma separated, used for AI scoring
  min_experience REAL NOT NULL DEFAULT 0,
  description TEXT NOT NULL DEFAULT '',
  status TEXT NOT NULL DEFAULT 'open',      -- open | closed
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS candidates (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  job_id INTEGER NOT NULL REFERENCES jobs(id),
  name TEXT, email TEXT, phone TEXT, language TEXT,
  summary TEXT, skills TEXT, experience_years REAL,
  score INTEGER, strengths TEXT, gaps TEXT, reasoning TEXT,
  status TEXT NOT NULL,
  engine TEXT,                              -- claude | demo
  cv_path TEXT, cv_filename TEXT,
  email_subject TEXT, message_id TEXT, sender TEXT,
  created_at TEXT NOT NULL,
  assessment_sent_at TEXT
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_cand_email_job ON candidates(email, job_id);
CREATE UNIQUE INDEX IF NOT EXISTS ux_cand_message ON candidates(message_id) WHERE message_id != '';
CREATE TABLE IF NOT EXISTS events (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  kind TEXT NOT NULL,      -- processed | ignored | duplicate | failed | assessment
  detail TEXT NOT NULL,
  created_at TEXT NOT NULL
);
"""

def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

@contextmanager
def conn():
    c = sqlite3.connect(DB_PATH, timeout=15)
    c.row_factory = sqlite3.Row
    try:
        yield c
        c.commit()
    finally:
        c.close()

def init_db() -> None:
    with conn() as c:
        c.executescript(SCHEMA)
        if c.execute("SELECT COUNT(*) FROM jobs").fetchone()[0] == 0:
            seed = [
                ("Automation Engineer", "automation,n8n,أتمتة,workflow",
                 "Python, n8n, REST APIs, SQL, LLM/AI integration", 2,
                 "Builds workflow automations and AI integrations for business processes."),
                ("Data Analyst", "data analyst,analytics,تحليل البيانات",
                 "SQL, Excel, Power BI, Python, Statistics", 2,
                 "Turns business data into dashboards and insights."),
            ]
            for t, k, s, m, d in seed:
                c.execute("INSERT INTO jobs(title,keywords,required_skills,min_experience,description,created_at)"
                          " VALUES(?,?,?,?,?,?)", (t, k, s, m, d, now()))

def log_event(kind: str, detail: str) -> None:
    with conn() as c:
        c.execute("INSERT INTO events(kind,detail,created_at) VALUES(?,?,?)", (kind, detail, now()))

def candidate_dict(row: sqlite3.Row) -> dict:
    d = dict(row)
    for f in ("skills", "strengths", "gaps"):
        try:
            d[f] = json.loads(d[f] or "[]")
        except json.JSONDecodeError:
            d[f] = []
    return d
