"""FastAPI app. n8n talks to /api/intake and /assessment-sent; the dashboard uses everything else."""
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

from . import config
from .db import candidate_dict, conn, init_db, log_event, now
from .pipeline import process_cv, trigger_assessment


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(title="AI Recruitment Screening", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:3000"],
                   allow_methods=["*"], allow_headers=["*"])


def require_key(x_api_key: str = Header(default="")):
    if x_api_key != config.INTERNAL_API_KEY:
        raise HTTPException(401, "Invalid API key")


# ---------- health ----------
@app.get("/api/health")
def health():
    return {"ok": True, "ai_engine": "groq" if config.GROQ_API_KEY else "claude" if config.ANTHROPIC_API_KEY else "demo",
            "auto_send": config.AUTO_SEND, "assessment_threshold": config.ASSESSMENT_THRESHOLD,
            "review_threshold": config.REVIEW_THRESHOLD}


# ---------- intake (called by n8n workflow 1) ----------
@app.post("/api/intake", dependencies=[Depends(require_key)])
def intake(subject: str = Form(""), sender: str = Form(""), message_id: str = Form(""),
           file: UploadFile | None = File(None)):
    data = file.file.read() if file else None
    return process_cv(data, file.filename if file else "", subject, sender, message_id)


# ---------- jobs ----------
class JobIn(BaseModel):
    title: str
    keywords: str = ""
    required_skills: str = ""
    min_experience: float = 0
    description: str = ""


@app.get("/api/jobs")
def list_jobs():
    with conn() as c:
        rows = c.execute("""SELECT j.*, (SELECT COUNT(*) FROM candidates WHERE job_id=j.id) AS applicants
                            FROM jobs j ORDER BY j.status, j.id""").fetchall()
    return [dict(r) for r in rows]


@app.post("/api/jobs")
def create_job(job: JobIn):
    if not job.title.strip():
        raise HTTPException(422, "Title is required")
    with conn() as c:
        cur = c.execute("INSERT INTO jobs(title,keywords,required_skills,min_experience,description,created_at)"
                        " VALUES(?,?,?,?,?,?)", (job.title.strip(), job.keywords, job.required_skills,
                                                  job.min_experience, job.description, now()))
    return {"id": cur.lastrowid}


@app.patch("/api/jobs/{job_id}/toggle")
def toggle_job(job_id: int):
    with conn() as c:
        c.execute("UPDATE jobs SET status=CASE status WHEN 'open' THEN 'closed' ELSE 'open' END WHERE id=?",
                  (job_id,))
    return {"ok": True}


# ---------- candidates ----------
@app.get("/api/candidates")
def list_candidates(job_id: int | None = None, status: str | None = None,
                    min_score: int = 0, search: str = ""):
    q = ("SELECT c.*, j.title AS position FROM candidates c JOIN jobs j ON j.id=c.job_id "
         "WHERE c.score >= ?")
    args: list = [min_score]
    if job_id:
        q += " AND c.job_id=?"; args.append(job_id)
    if status:
        q += " AND c.status=?"; args.append(status)
    if search:
        q += " AND (c.name LIKE ? OR c.email LIKE ? OR c.skills LIKE ?)"
        args += [f"%{search}%"] * 3
    q += " ORDER BY c.score DESC, c.created_at DESC"
    with conn() as c:
        return [candidate_dict(r) for r in c.execute(q, args)]


@app.get("/api/candidates/{cid}")
def get_candidate(cid: int):
    with conn() as c:
        row = c.execute("SELECT c.*, j.title AS position FROM candidates c JOIN jobs j ON j.id=c.job_id "
                        "WHERE c.id=?", (cid,)).fetchone()
    if not row:
        raise HTTPException(404, "Candidate not found")
    return candidate_dict(row)


@app.get("/api/candidates/{cid}/cv")
def download_cv(cid: int):
    with conn() as c:
        row = c.execute("SELECT cv_path, cv_filename FROM candidates WHERE id=?", (cid,)).fetchone()
    if not row or not Path(row["cv_path"]).exists():
        raise HTTPException(404, "CV file not found")
    return FileResponse(row["cv_path"], filename=row["cv_filename"], content_disposition_type="inline")


@app.post("/api/candidates/{cid}/approve")
def approve(cid: int):
    """HR clicks 'Send assessment' on the dashboard."""
    with conn() as c:
        row = c.execute("SELECT status FROM candidates WHERE id=?", (cid,)).fetchone()
    if not row:
        raise HTTPException(404, "Candidate not found")
    if row["status"] not in ("Pending Approval", "Manual Review", "Not Shortlisted"):
        raise HTTPException(409, f"Cannot send assessment while status is '{row['status']}'")
    if not trigger_assessment(cid):
        raise HTTPException(502, "Could not reach n8n. Check the activity log.")
    return {"ok": True}


@app.post("/api/candidates/{cid}/assessment-sent", dependencies=[Depends(require_key)])
def assessment_sent(cid: int):
    """Callback from n8n workflow 2 after the email was really sent."""
    with conn() as c:
        c.execute("UPDATE candidates SET status='Assessment Sent', assessment_sent_at=? WHERE id=?", (now(), cid))
        row = c.execute("SELECT name FROM candidates WHERE id=?", (cid,)).fetchone()
    log_event("assessment", f"Assessment email sent to {row['name'] if row else cid}")
    return {"ok": True}


# ---------- dashboard numbers ----------
@app.get("/api/stats")
def stats():
    with conn() as c:
        one = lambda q: c.execute(q).fetchone()[0]  # noqa: E731
        return {
            "total": one("SELECT COUNT(*) FROM candidates"),
            "avg_score": round(one("SELECT COALESCE(AVG(score),0) FROM candidates")),
            "assessments_sent": one("SELECT COUNT(*) FROM candidates WHERE status='Assessment Sent'"),
            "awaiting_hr": one("SELECT COUNT(*) FROM candidates WHERE status IN ('Pending Approval','Manual Review')"),
            "open_positions": one("SELECT COUNT(*) FROM jobs WHERE status='open'"),
            "ignored_or_failed": one("SELECT COUNT(*) FROM events WHERE kind IN ('ignored','failed')"),
        }


@app.get("/api/events")
def events(limit: int = 15):
    with conn() as c:
        return [dict(r) for r in c.execute("SELECT * FROM events ORDER BY id DESC LIMIT ?", (limit,))]
