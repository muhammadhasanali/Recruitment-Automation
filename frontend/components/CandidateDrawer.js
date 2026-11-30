"use client";
import { useState } from "react";
import ScoreRail from "./ScoreRail";
import { send, timeAgo } from "../lib/api";

const CAN_SEND = ["Pending Approval", "Manual Review", "Not Shortlisted"];

export default function CandidateDrawer({ c, onClose, onChanged, health }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function approve() {
    if (!window.confirm(`Send the assessment link to ${c.name || c.email}?`)) return;
    setBusy(true);
    setError("");
    try {
      await send(`/api/candidates/${c.id}/approve`);
      onChanged();
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <div className="overlay" onClick={onClose} />
      <aside className="drawer" aria-label="Candidate details">
        <button className="close" onClick={onClose} aria-label="Close details">Close</button>
        <h2 dir="auto">{c.name || "Unnamed candidate"}</h2>
        <p className="muted">{c.position} · {c.email || "no email found"} · {c.phone || "no phone"}</p>

        <ScoreRail score={c.score} review={health?.review_threshold} assess={health?.assessment_threshold} />
        <p className="reason" dir="auto">{c.reasoning}</p>

        <h3>Summary</h3>
        <p dir="auto">{c.summary}</p>

        <div className="two">
          <div>
            <h3>Strengths</h3>
            <ul>{c.strengths.map((s, i) => <li key={i} dir="auto">{s}</li>)}</ul>
          </div>
          <div>
            <h3>Gaps</h3>
            <ul>{c.gaps.map((s, i) => <li key={i} dir="auto">{s}</li>)}</ul>
          </div>
        </div>

        <h3>Skills found</h3>
        <p className="chips">{c.skills.map((s, i) => <span key={i} dir="auto">{s}</span>)}</p>

        <p className="muted small">
          {c.experience_years} years experience · {c.language} CV · analysed by {c.engine} · received {timeAgo(c.created_at)}
          {c.assessment_sent_at && ` · assessment sent ${timeAgo(c.assessment_sent_at)}`}
        </p>

        {error && <p className="error">{error}</p>}
        <div className="actions">
          <a className="btn" href={`/api/candidates/${c.id}/cv`} target="_blank" rel="noreferrer">View full CV</a>
          {CAN_SEND.includes(c.status) && (
            <button className="btn primary" onClick={approve} disabled={busy}>
              {busy ? "Sending…" : "Send assessment"}
            </button>
          )}
        </div>
      </aside>
    </>
  );
}
