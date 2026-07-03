const BASE = "/api/qualityops";

async function request(method, path, body) {
  const res = await fetch(`${BASE}${path}`, {
    method,
    headers: { "Content-Type": "application/json" },
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || `HTTP ${res.status}`);
  }
  return res.json();
}

export const api = {
  // Evaluations
  listEvaluations: (params = {}) => {
    const qs = new URLSearchParams(
      Object.fromEntries(Object.entries(params).filter(([, v]) => v != null))
    ).toString();
    return request("GET", `/evaluations${qs ? "?" + qs : ""}`);
  },
  getEvaluation: (id) => request("GET", `/evaluations/${id}`),
  createEvaluation: (body) => request("POST", "/evaluations", body),
  overrideVerdict: (id, body) => request("POST", `/evaluations/${id}/override`, body),

  // Simulation
  simulate: (body) => request("POST", "/simulate", body),
  listSampleJobs: () => request("GET", "/sample-jobs"),

  // Policies
  listPolicies: () => request("GET", "/policies"),
  updatePolicy: (id, body) => request("PATCH", `/policies/${id}`, body),

  // Stats
  getStats: () => request("GET", "/stats"),
};
