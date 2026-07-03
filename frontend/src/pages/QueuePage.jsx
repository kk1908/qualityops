import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api/client";
import VerdictBadge from "../components/VerdictBadge";

const VERDICT_OPTIONS = ["", "approve", "warn", "retry", "escalate", "reject"];

const styles = {
  page: { padding: "24px 32px", maxWidth: 1100, margin: "0 auto" },
  header: { display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 20 },
  title: { fontSize: 22, fontWeight: 700, color: "#1e3a5f" },
  controls: { display: "flex", gap: 12, alignItems: "center" },
  select: {
    padding: "6px 12px", borderRadius: 6, border: "1px solid #d1d5db",
    fontSize: 13, background: "#fff", cursor: "pointer",
  },
  table: { width: "100%", borderCollapse: "collapse", background: "#fff",
           borderRadius: 10, overflow: "hidden",
           boxShadow: "0 1px 4px rgba(0,0,0,0.08)" },
  th: { padding: "10px 14px", textAlign: "left", fontSize: 12,
        fontWeight: 600, textTransform: "uppercase", letterSpacing: "0.05em",
        color: "#6b7280", background: "#f9fafb", borderBottom: "1px solid #e5e7eb" },
  td: { padding: "11px 14px", fontSize: 13, borderBottom: "1px solid #f3f4f6", color: "#374151" },
  link: { color: "#2563eb", textDecoration: "none", fontWeight: 500 },
  stats: { display: "flex", gap: 14, marginBottom: 20, flexWrap: "wrap" },
  statCard: {
    background: "#fff", borderRadius: 8, padding: "12px 20px",
    boxShadow: "0 1px 3px rgba(0,0,0,0.06)", minWidth: 100,
    textAlign: "center",
  },
  statNum: { fontSize: 24, fontWeight: 700, color: "#1e3a5f" },
  statLabel: { fontSize: 11, color: "#9ca3af", textTransform: "uppercase", letterSpacing: "0.05em" },
};

export default function QueuePage() {
  const [evaluations, setEvaluations] = useState([]);
  const [total, setTotal] = useState(0);
  const [verdictFilter, setVerdictFilter] = useState("");
  const [stats, setStats] = useState({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const params = {};
      if (verdictFilter) params.verdict = verdictFilter;
      const [data, statsData] = await Promise.all([
        api.listEvaluations(params),
        api.getStats(),
      ]);
      setEvaluations(data.items);
      setTotal(data.total);
      setStats(statsData.verdict_distribution || {});
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, [verdictFilter]);

  const fmt = (iso) => iso ? new Date(iso).toLocaleString() : "—";
  const truncate = (s, n = 40) => s && s.length > n ? s.slice(0, n) + "…" : s;

  return (
    <div style={styles.page}>
      <div style={styles.header}>
        <h1 style={styles.title}>Evaluation Queue</h1>
        <div style={styles.controls}>
          <label style={{ fontSize: 13, color: "#6b7280" }}>Filter by verdict:</label>
          <select
            style={styles.select}
            value={verdictFilter}
            onChange={(e) => setVerdictFilter(e.target.value)}
          >
            {VERDICT_OPTIONS.map((v) => (
              <option key={v} value={v}>{v || "All"}</option>
            ))}
          </select>
          <button
            onClick={load}
            style={{
              padding: "6px 14px", borderRadius: 6, border: "1px solid #d1d5db",
              background: "#fff", fontSize: 13, cursor: "pointer",
            }}
          >
            ↻ Refresh
          </button>
        </div>
      </div>

      {/* Stats row */}
      <div style={styles.stats}>
        {["approve","warn","retry","escalate","reject"].map((v) => (
          <div key={v} style={styles.statCard}>
            <div style={styles.statNum}>{stats[v] || 0}</div>
            <div style={styles.statLabel}>{v}</div>
          </div>
        ))}
      </div>

      {error && (
        <div style={{ background: "#fee2e2", color: "#991b1b", padding: 12, borderRadius: 8, marginBottom: 16 }}>
          Error: {error}
        </div>
      )}

      {loading ? (
        <p style={{ color: "#9ca3af", textAlign: "center", padding: 40 }}>Loading…</p>
      ) : evaluations.length === 0 ? (
        <div style={{ textAlign: "center", padding: 60, color: "#9ca3af" }}>
          <p style={{ fontSize: 16 }}>No evaluations found.</p>
          <p style={{ fontSize: 13, marginTop: 8 }}>
            Run a simulation from the <Link to="/simulate" style={styles.link}>Simulate</Link> page.
          </p>
        </div>
      ) : (
        <table style={styles.table}>
          <thead>
            <tr>
              <th style={styles.th}>ID</th>
              <th style={styles.th}>Use Case</th>
              <th style={styles.th}>Status</th>
              <th style={styles.th}>Verdict</th>
              <th style={styles.th}>Sim?</th>
              <th style={styles.th}>Reason Codes</th>
              <th style={styles.th}>Created</th>
            </tr>
          </thead>
          <tbody>
            {evaluations.map((e) => (
              <tr key={e.evaluation_request_id} style={{ cursor: "pointer" }}>
                <td style={styles.td}>
                  <Link
                    to={`/evaluations/${e.evaluation_request_id}`}
                    style={styles.link}
                  >
                    {e.evaluation_request_id.slice(0, 8)}…
                  </Link>
                </td>
                <td style={styles.td}>{e.use_case.replace(/_/g, " ")}</td>
                <td style={styles.td}><VerdictBadge verdict={e.status} /></td>
                <td style={styles.td}>
                  {e.verdict ? <VerdictBadge verdict={e.verdict} /> : "—"}
                </td>
                <td style={{ ...styles.td, textAlign: "center" }}>
                  {e.simulation_mode ? "✓" : ""}
                </td>
                <td style={styles.td}>
                  {e.reason_codes.length > 0 ? (
                    <span style={{ fontSize: 11, color: "#6b7280" }}>
                      {truncate(e.reason_codes.join(", "), 45)}
                    </span>
                  ) : "—"}
                </td>
                <td style={styles.td}>{fmt(e.created_at)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      <p style={{ marginTop: 12, fontSize: 12, color: "#9ca3af" }}>
        Showing {evaluations.length} of {total} evaluations
      </p>
    </div>
  );
}
