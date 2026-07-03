import React from "react";
import { Link, useLocation } from "react-router-dom";

const NAV_ITEMS = [
  { path: "/", label: "Queue" },
  { path: "/simulate", label: "Simulate" },
];

export default function Navbar() {
  const { pathname } = useLocation();
  return (
    <nav
      style={{
        background: "#1e3a5f",
        color: "#fff",
        padding: "0 24px",
        display: "flex",
        alignItems: "center",
        gap: 32,
        height: 52,
        boxShadow: "0 2px 8px rgba(0,0,0,0.15)",
      }}
    >
      <span style={{ fontWeight: 700, fontSize: 17, letterSpacing: "-0.02em", marginRight: 16 }}>
        ⚙️ QualityOps
      </span>
      {NAV_ITEMS.map((item) => {
        const active = pathname === item.path;
        return (
          <Link
            key={item.path}
            to={item.path}
            style={{
              color: active ? "#93c5fd" : "#cbd5e1",
              textDecoration: "none",
              fontSize: 14,
              fontWeight: active ? 600 : 400,
              borderBottom: active ? "2px solid #93c5fd" : "2px solid transparent",
              paddingBottom: 2,
              transition: "all 0.15s",
            }}
          >
            {item.label}
          </Link>
        );
      })}
    </nav>
  );
}
