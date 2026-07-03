import React from "react";

const COLORS = {
  approve: { bg: "#d1fae5", text: "#065f46", border: "#34d399" },
  warn:    { bg: "#fef3c7", text: "#92400e", border: "#fbbf24" },
  retry:   { bg: "#dbeafe", text: "#1e3a8a", border: "#60a5fa" },
  escalate:{ bg: "#ede9fe", text: "#5b21b6", border: "#a78bfa" },
  reject:  { bg: "#fee2e2", text: "#991b1b", border: "#f87171" },
  pending: { bg: "#f3f4f6", text: "#6b7280", border: "#d1d5db" },
  running: { bg: "#e0f2fe", text: "#0369a1", border: "#38bdf8" },
  completed:{ bg: "#d1fae5", text: "#065f46", border: "#34d399" },
  failed:  { bg: "#fee2e2", text: "#991b1b", border: "#f87171" },
};

export default function VerdictBadge({ verdict }) {
  const v = (verdict || "pending").toLowerCase();
  const c = COLORS[v] || COLORS.pending;
  return (
    <span
      style={{
        display: "inline-block",
        padding: "2px 10px",
        borderRadius: 12,
        fontSize: 12,
        fontWeight: 600,
        letterSpacing: "0.04em",
        textTransform: "uppercase",
        background: c.bg,
        color: c.text,
        border: `1px solid ${c.border}`,
      }}
    >
      {v}
    </span>
  );
}
