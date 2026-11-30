import { timeAgo } from "../lib/api";

export function SentPanel({ sent, onOpen }) {
  const list = [...sent].sort((a, b) => (b.assessment_sent_at || "").localeCompare(a.assessment_sent_at || ""));
  return (
    <div className="panel">
      <h2>Assessments sent <span className="count">{list.length}</span></h2>
      {list.length === 0 && <p className="muted small">Nobody has received an assessment yet. Candidates scoring 80% or more appear here once the link is emailed.</p>}
      <ul className="plain">
        {list.slice(0, 8).map((c) => (
          <li key={c.id}>
            <button className="linklike" onClick={() => onOpen(c.id)} dir="auto">{c.name || c.email}</button>
            <span className="muted small">{c.position} · {c.score}% · {timeAgo(c.assessment_sent_at)}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

const LABEL = { processed: "Processed", ignored: "Ignored", duplicate: "Duplicate", failed: "Failed", assessment: "Assessment" };

export function ActivityPanel({ events }) {
  return (
    <div className="panel">
      <h2>Activity</h2>
      {events.length === 0 && <p className="muted small">Waiting for the first email.</p>}
      <ul className="plain feed">
        {events.map((e) => (
          <li key={e.id} className={`ev ${e.kind}`}>
            <b>{LABEL[e.kind] || e.kind}</b>
            <span dir="auto">{e.detail}</span>
            <span className="muted small">{timeAgo(e.created_at)}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}
