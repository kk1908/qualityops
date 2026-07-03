import React from "react";
import { Routes, Route } from "react-router-dom";
import Navbar from "./components/Navbar";
import QueuePage from "./pages/QueuePage";
import DetailPage from "./pages/DetailPage";
import SimulatePage from "./pages/SimulatePage";

export default function App() {
  return (
    <div style={{ minHeight: "100vh", background: "#f4f6f9" }}>
      <Navbar />
      <Routes>
        <Route path="/" element={<QueuePage />} />
        <Route path="/evaluations/:id" element={<DetailPage />} />
        <Route path="/simulate" element={<SimulatePage />} />
      </Routes>
    </div>
  );
}
