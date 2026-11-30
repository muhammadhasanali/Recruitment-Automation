"""Pretends to be n8n: sends sample 'emails' to the backend so you can demo without Gmail.
Usage: python scripts/simulate_email.py [--key change-me] [--url http://localhost:8000]"""
import argparse, time
from pathlib import Path
import httpx

p = argparse.ArgumentParser()
p.add_argument("--url", default="http://localhost:8000")
p.add_argument("--key", default="change-me")
args = p.parse_args()
S = Path(__file__).resolve().parent / "sample_cvs"

SCENARIOS = [  # (file or None, subject, sender, what we expect)
 ("sara_khan_automation.docx", "Application - Automation Engineer", "sara.khan.demo@example.com", "high score"),
 ("ali_raza_data.docx", "Data Analyst application", "ali.raza.demo@example.com", "medium/high score"),
 ("mohammed_alharbi_arabic.docx", "طلب توظيف - Automation Engineer", "mohammed.demo@example.com", "Arabic CV, high score"),
 ("omar_chef_weak.docx", "Automation Engineer - my CV", "omar.demo@example.com", "low score"),
 ("sara_khan_automation.docx", "Automation Engineer (resend)", "sara.khan.demo@example.com", "duplicate"),
 ("corrupted.docx", "Data Analyst application", "broken@example.com", "unreadable file"),
 ("sara_khan_automation.docx", "Hello, lunch tomorrow?", "friend@example.com", "ignored: no keyword"),
 (None, "Automation Engineer - forgot attachment", "nofile@example.com", "ignored: no attachment"),
]
for i, (fname, subject, sender, expect) in enumerate(SCENARIOS, 1):
    files = {"file": (fname, (S / fname).read_bytes())} if fname else None
    r = httpx.post(f"{args.url}/api/intake", headers={"x-api-key": args.key}, timeout=120,
                   data={"subject": subject, "sender": sender, "message_id": f"sim-{int(time.time())}-{i}"},
                   files=files)
    print(f"{i}. [{expect}] -> {r.status_code} {r.json()}")
    time.sleep(1)
