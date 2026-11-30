"use client";
import { useState } from "react";
import useSWR from "swr";
import { fetcher, timeAgo } from "../lib/api";
import ScoreRail from "../components/ScoreRail";
import CandidateDrawer from "../components/CandidateDrawer";
import Positions from "../components/Positions";
import { SentPanel, ActivityPanel } from "../components/SidePanels";

// Every request below re-runs every 3 seconds, so new CVs and status changes appear without a page refresh.
const LIVE = { refreshInterval: 3000, keepPreviousData: true };

const STATUS_TABS = [
  ["", "All"],
  ["Pending Approval", "Ready to send"],
  ["Manual Review", "Manual review"],
  ["Assessment Sent", "Assessment sent"],
  ["Not Shortlisted", "Not shortlisted"],
];

export default function Dashboard() {
  const [view, setView] = useState("candidates");
  const [filters, setFilters] = useState({ job_id: "", status: "", min_score: 0, search: "" });
  const [openId, setOpenId] = useState(null);
  const [updated, setUpdated] = useState(null);

  const qs = new URLSearchParams(Object.entries(filters).filter(([, v]) => v !== "" && v !== 0)).toString();
  const { data: candidates = [], error, mutate } = useSWR(`/api/candidates?${qs}`, fetcher, {
    ...LIVE, onSuccess: () => setUpdated(new Date().toISOString()),
  });
  const { data: stats } = useSWR("/api/stats", fetcher, LIVE);
  const { data: jobs = [], mutate: mutateJobs } = useSWR("/api/jobs", fetcher, LIVE);
  const { data: events = [] } = useSWR("/api/events", fetcher, LIVE);
  const { data: sent = [] } = useSWR("/api/candidates?status=Assessment%20Sent", fetcher, LIVE);
  const { data: health } = useSWR("/api/health", fetcher, { refreshInterval: 15000 });

  const open = candidates.find((c) => c.id === openId) || sent.find((c) => c.id === openId);
  const set = (k) => (e) => setFilters({ ...filters, [k]: e.target.value });
  const refreshAll = () => mutate();

  return (
    <main>
      <header className="top">
        <div>
          <h1>Candidate screening</h1>
          <p className="muted">
            {error ? <span className="error">Backend not reachable. Is it running on port 8000?</span> : (
              <><span className="live" /> Live, updated {updated ? timeAgo(updated) : "…"}
              {health && <> · AI: {health.ai_engine === "demo" ? "demo mode" : health.ai_engine} · assessment at {health.assessment_threshold}%+
              · {health.auto_send ? "sent automatically" : "HR approves each send"}</>}</>
            )}
          </p>
        </div>
        <nav className="seg">
          <button className={view === "candidates" ? "on" : ""} onClick={() => setView("candidates")}>Candidates</button>
          <button className={view === "positions" ? "on" : ""} onClick={() => setView("positions")}>Positions</button>
        </nav>
      </header>

      {stats && (
        <div className="stats">
          <div><b>{stats.total}</b><span>CVs screened</span></div>
          <div><b>{stats.avg_score}%</b><span>Average match</span></div>
          <div><b>{stats.awaiting_hr}</b><span>Waiting for HR</span></div>
          <div><b>{stats.assessments_sent}</b><span>Assessments sent</span></div>
          <div><b>{stats.open_positions}</b><span>Open positions</span></div>
          <div><b>{stats.ignored_or_failed}</b><span>Emails skipped</span></div>
        </div>
      )}

      {view === "positions" ? (
        <Positions jobs={jobs} onChanged={() => mutateJobs()} />
      ) : (
        <div className="grid">
          <section className="panel list">
            <div className="filters">
              <div className="seg">
                {STATUS_TABS.map(([v, label]) => (
                  <button key={v} className={filters.status === v ? "on" : ""} onClick={() => setFilters({ ...filters, status: v })}>{label}</button>
                ))}
              </div>
              <select value={filters.job_id} onChange={set("job_id")} aria-label="Filter by position">
                <option value="">All positions</option>
                {jobs.map((j) => <option key={j.id} value={j.id}>{j.title}</option>)}
              </select>
              <select value={filters.min_score} onChange={(e) => setFilters({ ...filters, min_score: Number(e.target.value) })} aria-label="Minimum score">
                <option value={0}>Any score</option><option value={60}>60%+</option><option value={80}>80%+</option>
              </select>
              <input type="search" placeholder="Search name, email or skill" value={filters.search} onChange={set("search")} />
            </div>

            {candidates.length === 0 ? (
              <p className="empty">No candidates match. When an email with a CV and an open-position keyword in the subject arrives, it shows up here within seconds.</p>
            ) : (
              <ul className="rows">
                {candidates.map((c) => (
                  <li key={c.id} className="row" onClick={() => setOpenId(c.id)} tabIndex={0}
                      onKeyDown={(e) => e.key === "Enter" && setOpenId(c.id)}>
                    <div className="who">
                      <strong dir="auto">{c.name || c.email}</strong>
                      <span className="muted small">{c.position} · {timeAgo(c.created_at)}</span>
                    </div>
                    <ScoreRail score={c.score} review={health?.review_threshold} assess={health?.assessment_threshold} />
                    <p className="sum" dir="auto">{c.summary}</p>
                    <span className={`badge ${c.status.replace(/\s/g, "-").toLowerCase()}`}>{c.status}</span>
                    <a className="btn small-btn" href={`/api/candidates/${c.id}/cv`} target="_blank" rel="noreferrer"
                       onClick={(e) => e.stopPropagation()}>CV</a>
                  </li>
                ))}
              </ul>
            )}
          </section>

          <aside className="side">
            <SentPanel sent={sent} onOpen={setOpenId} />
            <ActivityPanel events={events} />
          </aside>
        </div>
      )}

      {open && <CandidateDrawer c={open} health={health} onClose={() => setOpenId(null)} onChanged={refreshAll} />}
    </main>
  );
}
