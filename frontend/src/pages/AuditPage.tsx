import { useQuery } from "@tanstack/react-query";

import { apiFetch } from "../api/client";
import type { AuditLogEntry } from "../types";

export function AuditPage() {
  const auditQuery = useQuery({
    queryKey: ["audit"],
    queryFn: () => apiFetch<AuditLogEntry[]>("/api/reports/audit?limit=50"),
  });

  return (
    <div className="card">
      <h1>Change Governance &amp; Audit Log</h1>
      <p className="muted">
        Immutable trail of task updates, AI proposal approvals, and rejections.
      </p>

      {auditQuery.isLoading ? (
        <p>Loading audit trail…</p>
      ) : auditQuery.isError ? (
        <p className="error">Failed to load audit logs.</p>
      ) : (
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Timestamp</th>
                <th>Actor</th>
                <th>Action</th>
                <th>Summary</th>
                <th>Before → After</th>
              </tr>
            </thead>
            <tbody>
              {(auditQuery.data ?? []).map((entry) => (
                <tr key={entry.id}>
                  <td className="muted">{new Date(entry.created_at).toLocaleString()}</td>
                  <td>{entry.actor_name}</td>
                  <td>
                    <span className="badge">{entry.action}</span>
                  </td>
                  <td>{entry.summary}</td>
                  <td style={{ fontSize: "0.8rem" }}>
                    <code>{JSON.stringify(entry.before_state)}</code> →{" "}
                    <code>{JSON.stringify(entry.after_state)}</code>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
