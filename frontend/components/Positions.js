"use client";
import { useState } from "react";
import { send } from "../lib/api";

const EMPTY = { title: "", keywords: "", required_skills: "", min_experience: 0, description: "" };

export default function Positions({ jobs, onChanged }) {
  const [form, setForm] = useState(EMPTY);
  const [error, setError] = useState("");
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  async function add(e) {
    e.preventDefault();
    setError("");
    try {
      await send("/api/jobs", "POST", { ...form, min_experience: Number(form.min_experience) || 0 });
      setForm(EMPTY);
      onChanged();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <section className="positions">
      <div className="panel">
        <h2>Open and closed positions</h2>
        <p className="muted small">An email is only processed when its subject contains the title or one of the keywords of an open position.</p>
        <table>
          <thead><tr><th>Position</th><th>Subject keywords</th><th>Required skills</th><th>Applicants</th><th /></tr></thead>
          <tbody>
            {jobs.map((j) => (
              <tr key={j.id}>
                <td><strong>{j.title}</strong><br /><span className="muted small">{j.status}</span></td>
                <td dir="auto">{j.keywords}</td>
                <td dir="auto">{j.required_skills}</td>
                <td>{j.applicants}</td>
                <td>
                  <button className="btn" onClick={async () => { await send(`/api/jobs/${j.id}/toggle`, "PATCH"); onChanged(); }}>
                    {j.status === "open" ? "Close position" : "Reopen position"}
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <form className="panel form" onSubmit={add}>
        <h2>Add a position</h2>
        <label>Job title<input required value={form.title} onChange={set("title")} placeholder="Automation Engineer" /></label>
        <label>Subject keywords (comma separated)<input value={form.keywords} onChange={set("keywords")} placeholder="automation, n8n, أتمتة" /></label>
        <label>Required skills (comma separated)<input value={form.required_skills} onChange={set("required_skills")} placeholder="Python, n8n, SQL" /></label>
        <label>Minimum experience (years)<input type="number" min="0" step="0.5" value={form.min_experience} onChange={set("min_experience")} /></label>
        <label>Description<textarea rows="3" value={form.description} onChange={set("description")} /></label>
        {error && <p className="error">{error}</p>}
        <button className="btn primary" type="submit">Add position</button>
      </form>
    </section>
  );
}
