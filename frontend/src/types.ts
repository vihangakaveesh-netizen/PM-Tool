export type UserRole = "admin" | "member";

export type User = {
  id: string;
  email: string;
  full_name: string;
  role: UserRole;
  is_active: boolean;
  created_at: string;
};

export type TaskStatus = "todo" | "in_progress" | "blocked" | "done";
export type TaskPriority = "low" | "medium" | "high" | "critical";
export type ProposalStatus = "pending" | "approved" | "rejected";

export type Project = {
  id: string;
  name: string;
  key: string;
  description: string;
  owner_id: string;
  created_at: string;
};

export type ProgressSnapshot = {
  timestamp: string;
  planned_progress: number;
  actual_progress: number;
  status: TaskStatus;
  note: string;
};

export type Task = {
  id: string;
  project_id: string;
  code: string;
  title: string;
  description: string;
  assignee_name: string;
  status: TaskStatus;
  priority: TaskPriority;
  planned_progress: number;
  actual_progress: number;
  blocker: string | null;
  history: ProgressSnapshot[];
  created_at: string;
  updated_at: string;
};

export type Transcript = {
  id: string;
  project_id: string;
  title: string;
  meeting_date: string;
  raw_text: string;
  uploaded_by: string;
  extraction_mode: string;
  proposal_count: number;
  created_at: string;
};

export type Proposal = {
  id: string;
  project_id: string;
  transcript_id: string;
  task_id: string | null;
  task_code: string;
  task_title: string;
  speaker: string;
  evidence_quote: string;
  proposed_status: TaskStatus;
  proposed_progress: number;
  blocker_note: string | null;
  confidence: number;
  match_score: number;
  status: ProposalStatus;
  reviewed_by: string | null;
  reviewed_at: string | null;
  created_at: string;
};

export type TranscriptIngestResponse = {
  transcript: Transcript;
  proposals: Proposal[];
};

export type OverviewReport = {
  kpis: {
    total_tasks: number;
    completed_tasks: number;
    blocked_tasks: number;
    pending_proposals: number;
    avg_planned_progress: number;
    avg_actual_progress: number;
  };
  status_breakdown: Array<{ status: string; key: TaskStatus; count: number }>;
  planned_vs_actual: Array<{ code: string; title: string; planned: number; actual: number }>;
};

export type AuditLogEntry = {
  id: string;
  project_id: string | null;
  actor_email: string;
  actor_name: string;
  action: string;
  target_type: string;
  target_id: string;
  summary: string;
  before_state: Record<string, unknown>;
  after_state: Record<string, unknown>;
  created_at: string;
};
