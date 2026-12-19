import { FormEvent, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { ApiError, apiFetch } from "../api/client";
import type { Project, Proposal, TaskStatus, TranscriptIngestResponse } from "../types";

const SAMPLE_TITLE = "Sprint 14 Release Standup";

const SAMPLE_TRANSCRIPT = `Host: Morning all, quick round-robin for the Q1 telco release. Blockers first please.
Vihanga: Completed TEL-1 REST/SOAP billing gateway endpoint validation today, all Postman and SoapUI checks passed at 100%.
Kasun: TEL-3 Micro Focus Dimensions CM webhook bridge is blocked by firewall rule approval from Ops, currently at 40%.
Amaya: Continuing work on TEL-4 Dockerize local QA environment, now at 75% after fixing the Angular container build.
Vihanga: Started TEL-5 KTLO incident runbook for release handoff, 25% drafted.
Host: Thanks everyone, I'll chase the Ops firewall ticket after this call.`;

export function TranscriptsPage() {
  const queryClient = useQueryClient();

  const projectsQuery = useQuery({
    queryKey: ["projects"],
    queryFn: () => apiFetch<Project[]>("/api/projects"),
  });
  const activeProject = projectsQuery.data?.[0];

  const proposalsQuery = useQuery({
    queryKey: ["proposals", activeProject?.id ?? "all"],
    queryFn: () =>
      apiFetch<Proposal[]>(
        activeProject ? `/api/proposals?project_id=${activeProject.id}` : "/api/proposals",
      ),
  });

  const [title, setTitle] = useState("Daily Release Standup");
  const [meetingDate, setMeetingDate] = useState(new Date().toISOString().slice(0, 10));
  const [rawText, setRawText] = useState("");
  const [lastMode, setLastMode] = useState<string | null>(null);
  const [overrides, setOverrides] = useState<
    Record<string, { status: TaskStatus; progress: number }>
  >({});

  const invalidateAll = () => {
    void queryClient.invalidateQueries({ queryKey: ["proposals"] });
    void queryClient.invalidateQueries({ queryKey: ["tasks"] });
    void queryClient.invalidateQueries({ queryKey: ["overview"] });
    void queryClient.invalidateQueries({ queryKey: ["audit"] });
  };

  const ingestMutation = useMutation({
    mutationFn: () =>
      apiFetch<TranscriptIngestResponse>("/api/transcripts", {
        method: "POST",
        body: JSON.stringify({
          project_id: activeProject?.id,
          title,
          meeting_date: meetingDate,
          raw_text: rawText,
        }),
      }),
    onSuccess: (data) => {
      setLastMode(data.transcript.extraction_mode);
      setRawText("");
      invalidateAll();
    },
  });

  const approveMutation = useMutation({
    mutationFn: (p: Proposal) => {
      const ov = overrides[p.id];
      return apiFetch<Proposal>(`/api/proposals/${p.id}/approve`, {
        method: "POST",
        body: JSON.stringify({
          proposed_status: ov?.status ?? p.proposed_status,
          proposed_progress: ov?.progress ?? p.proposed_progress,
          blocker_note: p.blocker_note,
        }),
      });
    },
    onSuccess: invalidateAll,
  });

  const rejectMutation = useMutation({
    mutationFn: (id: string) =>
      apiFetch<Proposal>(`/api/proposals/${id}/reject`, { method: "POST" }),
    onSuccess: invalidateAll,
  });

  function onSubmit(e: FormEvent) {
    e.preventDefault();
    if (!activeProject || !rawText.trim()) return;
    ingestMutation.mutate();
  }

  const pendingProposals = (proposalsQuery.data ?? []).filter((p) => p.status === "pending");
  const reviewedProposals = (proposalsQuery.data ?? []).filter((p) => p.status !== "pending");

  return (
    <div className="split-grid">
      <div className="card">
        <div className="row-between">
          <h1>Ingest Standup Transcript</h1>
          <button
            type="button"
            className="ghost"
            onClick={() => {
              setTitle(SAMPLE_TITLE);
              setMeetingDate(new Date().toISOString().slice(0, 10));
              setRawText(SAMPLE_TRANSCRIPT);
            }}
          >
            Load Sample Standup
          </button>
        </div>
        <p className="muted">
          AI extracts task matches, status changes, and blockers into a human review queue before updating any board data.
        </p>
        <p className="muted" style={{ fontSize: "0.85rem" }}>
          Try it: <strong>Load Sample Standup</strong> → <strong>Extract AI Proposals</strong> → approve or
          reject each proposal on the right.
        </p>
        <form onSubmit={onSubmit}>
          <label>
            Meeting Title
            <input value={title} onChange={(e) => setTitle(e.target.value)} required />
          </label>
          <label>
            Date
            <input type="date" value={meetingDate} onChange={(e) => setMeetingDate(e.target.value)} required />
          </label>
          <label>
            Transcript (`Speaker: update` format)
            <textarea
              rows={9}
              value={rawText}
              onChange={(e) => setRawText(e.target.value)}
              placeholder="Paste standup notes or click 'Load Sample Standup'..."
              required
            />
          </label>
          {lastMode ? (
            <p className="muted" style={{ fontSize: "0.85rem" }}>
              Last extraction completed using <strong>{lastMode}</strong> mode.
            </p>
          ) : null}
          {ingestMutation.isError ? (
            <p className="error" style={{ fontSize: "0.85rem" }}>
              {ingestMutation.error instanceof ApiError
                ? ingestMutation.error.message
                : "Extraction failed. Please try again."}
            </p>
          ) : null}
          {!projectsQuery.isLoading && !activeProject ? (
            <p className="muted" style={{ fontSize: "0.85rem" }}>
              No project found. Enable demo seeding or create a project first.
            </p>
          ) : null}
          <button type="submit" disabled={!activeProject || ingestMutation.isPending}>
            {ingestMutation.isPending ? "Extracting…" : "Extract AI Proposals"}
          </button>
        </form>
      </div>

      <div className="stack">
        <div className="card">
          <div className="row-between">
            <h2>Human-in-the-Loop Approval Queue</h2>
            <span className="badge">{pendingProposals.length} pending</span>
          </div>
          {pendingProposals.length === 0 ? (
            <p className="muted">No pending proposals. Ingest a transcript on the left to generate updates.</p>
          ) : (
            <div className="stack">
              {pendingProposals.map((p) => {
                const ov = overrides[p.id] ?? {
                  status: p.proposed_status,
                  progress: p.proposed_progress,
                };
                return (
                  <div key={p.id} className="kanban-card" style={{ marginBottom: 0 }}>
                    <div className="row-between">
                      <strong>
                        {p.task_code ? `${p.task_code} — ` : ""}
                        {p.task_title}
                      </strong>
                      <span className="badge">{Math.round(p.confidence * 100)}% conf</span>
                    </div>
                    <div className="muted" style={{ fontSize: "0.85rem" }}>
                      Speaker: <strong>{p.speaker}</strong> · Match {Math.round(p.match_score * 100)}%
                    </div>
                    <blockquote className="quote-box">“{p.evidence_quote}”</blockquote>
                    {p.blocker_note ? (
                      <div className="error" style={{ fontSize: "0.85rem" }}>
                        Detected blocker: {p.blocker_note}
                      </div>
                    ) : null}
                    <div style={{ display: "grid", gridTemplateColumns: "1fr 90px", gap: "0.5rem" }}>
                      <select
                        value={ov.status}
                        onChange={(e) =>
                          setOverrides((prev) => ({
                            ...prev,
                            [p.id]: { ...ov, status: e.target.value as TaskStatus },
                          }))
                        }
                      >
                        <option value="todo">To Do</option>
                        <option value="in_progress">In Progress</option>
                        <option value="blocked">Blocked</option>
                        <option value="done">Done</option>
                      </select>
                      <input
                        type="number"
                        min={0}
                        max={100}
                        value={ov.progress}
                        onChange={(e) =>
                          setOverrides((prev) => ({
                            ...prev,
                            [p.id]: {
                              ...ov,
                              progress: Math.max(0, Math.min(100, Number(e.target.value) || 0)),
                            },
                          }))
                        }
                      />
                    </div>
                    <div style={{ display: "flex", gap: "0.5rem" }}>
                      <button
                        type="button"
                        className="success"
                        disabled={approveMutation.isPending}
                        onClick={() => approveMutation.mutate(p)}
                      >
                        Approve &amp; Apply
                      </button>
                      <button
                        type="button"
                        className="ghost"
                        disabled={rejectMutation.isPending}
                        onClick={() => rejectMutation.mutate(p.id)}
                      >
                        Reject
                      </button>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {reviewedProposals.length > 0 ? (
          <div className="card">
            <h3>Recently Reviewed</h3>
            <ul className="user-list">
              {reviewedProposals.slice(0, 5).map((p) => (
                <li key={p.id}>
                  <span>
                    <strong>{p.task_code || p.task_title}</strong> — {p.proposed_status} ({p.proposed_progress}%)
                  </span>
                  <span className={`badge ${p.status === "approved" ? "done" : "blocked"}`}>
                    {p.status}
                  </span>
                  <span className="muted" style={{ fontSize: "0.8rem" }}>
                    {p.reviewed_by}
                  </span>
                </li>
              ))}
            </ul>
          </div>
        ) : null}
      </div>
    </div>
  );
}
