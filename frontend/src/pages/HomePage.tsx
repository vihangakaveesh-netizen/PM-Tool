import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { apiFetch, getStoredToken } from "../api/client";
import type { OverviewReport, Project } from "../types";

export function HomePage() {
  const projectsQuery = useQuery({
    queryKey: ["projects"],
    queryFn: () => apiFetch<Project[]>("/api/projects"),
  });

  const activeProject = projectsQuery.data?.[0];

  const overviewQuery = useQuery({
    queryKey: ["overview", activeProject?.id ?? "all"],
    queryFn: () =>
      apiFetch<OverviewReport>(
        activeProject ? `/api/reports/overview?project_id=${activeProject.id}` : "/api/reports/overview",
      ),
  });

  const kpis = overviewQuery.data?.kpis;

  async function handleExportCsv() {
    const base = import.meta.env.VITE_API_URL ?? "";
    const token = getStoredToken();
    const qs = activeProject ? `?project_id=${activeProject.id}` : "";
    const res = await fetch(`${base}/api/reports/export.csv${qs}`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
      credentials: "include",
    });
    if (!res.ok) return;
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "pm-tool-sprint-report.csv";
    a.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div className="stack">
      <div className="card row-between">
        <div>
          <h1>{activeProject ? `${activeProject.key}: ${activeProject.name}` : "Workspace Overview"}</h1>
          <p className="muted" style={{ marginBottom: 0 }}>
            {activeProject?.description || "Track sprint velocity, blockers, and human-reviewed AI standup proposals."}
          </p>
        </div>
        <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
          <Link to="/transcripts">
            <button type="button">Process Standup</button>
          </Link>
          <Link to="/board">
            <button type="button" className="ghost">
              Open Kanban
            </button>
          </Link>
          <button type="button" className="ghost" onClick={() => void handleExportCsv()}>
            Export CSV (Power BI)
          </button>
        </div>
      </div>

      {overviewQuery.isLoading ? (
        <div className="card">Loading overview metrics…</div>
      ) : overviewQuery.isError ? (
        <div className="card error">Failed to load overview metrics.</div>
      ) : (
        <>
          <div className="kpi-grid">
            <div className="card">
              <div className="muted">Total Tasks</div>
              <div className="kpi-value">{kpis?.total_tasks ?? 0}</div>
              <div className="muted">{kpis?.completed_tasks ?? 0} completed</div>
            </div>
            <div className="card">
              <div className="muted">Actual vs Planned</div>
              <div className="kpi-value">{kpis?.avg_actual_progress ?? 0}%</div>
              <div className="muted">Target: {kpis?.avg_planned_progress ?? 0}%</div>
            </div>
            <div className="card">
              <div className="muted">Blocked Tasks</div>
              <div className="kpi-value" style={{ color: (kpis?.blocked_tasks ?? 0) > 0 ? "#cf222e" : "inherit" }}>
                {kpis?.blocked_tasks ?? 0}
              </div>
              <div className="muted">Needs escalation</div>
            </div>
            <div className="card">
              <div className="muted">Pending AI Proposals</div>
              <div className="kpi-value" style={{ color: "#1f6feb" }}>
                {kpis?.pending_proposals ?? 0}
              </div>
              <div className="muted">Awaiting human review</div>
            </div>
          </div>

          <div className="charts-grid">
            <div className="card">
              <h2>Planned vs. Actual Progress (%)</h2>
              <div style={{ width: "100%", height: 280 }}>
                <ResponsiveContainer>
                  <BarChart data={overviewQuery.data?.planned_vs_actual ?? []}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="code" />
                    <YAxis domain={[0, 100]} />
                    <Tooltip />
                    <Legend />
                    <Bar dataKey="planned" name="Planned %" fill="#94a3b8" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="actual" name="Actual %" fill="#1f6feb" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="card">
              <h2>Task Status Distribution</h2>
              <div style={{ width: "100%", height: 280 }}>
                <ResponsiveContainer>
                  <BarChart data={overviewQuery.data?.status_breakdown ?? []}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="status" />
                    <YAxis allowDecimals={false} />
                    <Tooltip />
                    <Bar dataKey="count" name="Tasks" fill="#0969da" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
