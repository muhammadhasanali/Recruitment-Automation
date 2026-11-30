"""The whole CV flow in one function: validate -> match job -> extract -> AI -> save -> decide."""
import json
import re
import uuid
from pathlib import Path

import httpx

from . import config
from .ai import analyse
from .db import candidate_dict, conn, log_event, now
from .extract import extract_text

EMAIL_RE = re.compile(r"^[\w.+-]+@[\w-]+\.[\w.-]+$")


def match_job(subject: str) -> dict | None:
    """Return the open job whose title/keywords appear most often in the email subject."""
    subject = (subject or "").lower()
    best, best_hits = None, 0
    with conn() as c:
        jobs = [dict(r) for r in c.execute("SELECT * FROM jobs WHERE status='open'")]
    for job in jobs:
        words = [job["title"]] + job["keywords"].split(",")
        hits = sum(1 for w in words if w.strip() and w.strip().lower() in subject)
        if hits > best_hits:
            best, best_hits = job, hits
    return best


def decide_status(score: int) -> str:
    if score >= config.ASSESSMENT_THRESHOLD:
        return "Pending Approval"
    if score >= config.REVIEW_THRESHOLD:
        return "Manual Review"
    return "Not Shortlisted"


def trigger_assessment(candidate_id: int) -> bool:
    """Ask n8n (workflow 2) to email the assessment link. n8n calls us back when sent."""
    if not config.N8N_ASSESSMENT_WEBHOOK:
        log_event("failed", f"Candidate #{candidate_id}: N8N_ASSESSMENT_WEBHOOK is not set")
        return False
    with conn() as c:
        row = c.execute("SELECT c.*, j.title AS position FROM candidates c JOIN jobs j ON j.id=c.job_id "
                        "WHERE c.id=?", (candidate_id,)).fetchone()
    if not row or not row["email"]:
        log_event("failed", f"Candidate #{candidate_id}: no email address to send to")
        return False
    payload = {"candidate_id": row["id"], "name": row["name"], "email": row["email"],
               "position": row["position"], "score": row["score"],
               "assessment_link": f"{config.ASSESSMENT_LINK}?candidate={row['id']}"}
    try:
        httpx.post(config.N8N_ASSESSMENT_WEBHOOK, json=payload, timeout=15).raise_for_status()
    except Exception as e:  # noqa: BLE001
        log_event("failed", f"Could not reach n8n for candidate #{candidate_id}: {e}")
        return False
    with conn() as c:
        c.execute("UPDATE candidates SET status='Sending Assessment' WHERE id=?", (candidate_id,))
    return True


def process_cv(data: bytes | None, filename: str, subject: str, sender: str, message_id: str) -> dict:
    subject, sender, message_id = subject or "", sender or "", message_id or ""

    # 1) Guard rails (error handling shown in the demo)
    if not data or not filename:
        log_event("ignored", f"No attachment | {subject[:60]}")
        return {"result": "ignored", "reason": "no_attachment"}
    if Path(filename).suffix.lower() not in config.ALLOWED_EXT:
        log_event("ignored", f"Unsupported file '{filename}' | {subject[:60]}")
        return {"result": "ignored", "reason": "unsupported_file_type"}
    if len(data) > config.MAX_FILE_MB * 1024 * 1024:
        log_event("failed", f"File too large '{filename}'")
        return {"result": "failed", "reason": "file_too_large"}

    # 2) Subject must contain an open position keyword
    job = match_job(subject)
    if not job:
        log_event("ignored", f"Subject has no open-position keyword: \"{subject[:60]}\"")
        return {"result": "ignored", "reason": "no_keyword_match"}

    # 3) Duplicate email message
    with conn() as c:
        if message_id and c.execute("SELECT 1 FROM candidates WHERE message_id=?", (message_id,)).fetchone():
            return {"result": "duplicate", "reason": "message_already_processed"}

    # 4) Extract text
    try:
        text = extract_text(data, filename)
    except Exception as e:  # noqa: BLE001  (corrupted / password protected file)
        log_event("failed", f"Could not read '{filename}' from {sender}: {e}")
        return {"result": "failed", "reason": "unreadable_file"}
    scanned_pdf = filename.lower().endswith(".pdf") and len(text) < 100
    if len(text) < 100 and not scanned_pdf:
        log_event("failed", f"'{filename}' from {sender} has almost no text")
        return {"result": "failed", "reason": "empty_cv"}

    # 5) AI analysis + validation
    try:
        a = analyse(text, job, pdf_bytes=data if scanned_pdf else None)
    except Exception as e:  # noqa: BLE001
        log_event("failed", f"AI analysis failed for '{filename}': {e}")
        return {"result": "failed", "reason": "ai_error"}

    email = a.email.strip().lower()
    if not EMAIL_RE.match(email):
        m = re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", sender)  # fall back to the sender address
        email = m.group(0).lower() if m else ""

    # 6) Duplicate candidate for the same job
    with conn() as c:
        if email and c.execute("SELECT 1 FROM candidates WHERE email=? AND job_id=?", (email, job["id"])).fetchone():
            log_event("duplicate", f"{email} already applied for {job['title']}")
            return {"result": "duplicate", "reason": "candidate_already_applied"}

    # 7) Save CV file + record
    safe_name = re.sub(r"[^\w.\-]", "_", Path(filename).name)
    cv_path = config.CV_DIR / f"{uuid.uuid4().hex[:8]}_{safe_name}"
    cv_path.write_bytes(data)
    status = decide_status(a.match_score)
    with conn() as c:
        cur = c.execute(
            """INSERT INTO candidates(job_id,name,email,phone,language,summary,skills,experience_years,score,
               strengths,gaps,reasoning,status,engine,cv_path,cv_filename,email_subject,message_id,sender,created_at)
               VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (job["id"], a.name, email, a.phone, a.language, a.summary, json.dumps(a.skills),
             a.experience_years, a.match_score, json.dumps(a.strengths), json.dumps(a.gaps), a.reasoning,
             status, a.engine, str(cv_path), filename, subject, message_id, sender, now()))
        cid = cur.lastrowid
    log_event("processed", f"{a.name or email} -> {job['title']} ({a.match_score}%)")

    # 8) 80+ and AUTO_SEND on -> send assessment through n8n; otherwise wait for HR approval
    if status == "Pending Approval" and config.AUTO_SEND:
        trigger_assessment(cid)
    with conn() as c:
        final = candidate_dict(c.execute("SELECT * FROM candidates WHERE id=?", (cid,)).fetchone())
    return {"result": "processed", "candidate_id": cid, "score": a.match_score, "status": final["status"]}
