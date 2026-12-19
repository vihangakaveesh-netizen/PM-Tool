import { FormEvent, useState } from "react";
import {
  DndContext,
  PointerSensor,
  useDraggable,
  useDroppable,
  useSensor,
  useSensors,
  type DragEndEvent,
} from "@dnd-kit/core";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";

import { ApiError, apiFetch } from "../api/client";
import type { Project, Task, TaskPriority, TaskStatus } from "../types";

const COLUMNS: Array<{ key: TaskStatus; label: string }> = [
  { key: "todo", label: "To Do" },
  { key: "in_progress", label: "In Progress" },
  { key: "blocked", label: "Blocked" },
  { key: "done", label: "Done" },
];

function TaskCard({
  task,
  onStatusChange,
  onProgressChange,
}: {
  task: Task;
  onStatusChange: (taskId: string, status: TaskStatus) => void;
  onProgressChange: (taskId: string, progress: number) => void;
}) {
  const { attributes, listeners, setNodeRef, transform, isDragging } = useDraggable({
    id: task.id,
  });

  const style = transform
    ? { transform: `translate3d(${transform.x}px, ${transform.y}px, 0)`, opacity: isDragging ? 0.7 : 1 }
    : undefined;

  return (
    <div ref={setNodeRef} style={style} className="kanban-card">
      <div className="row-between" {...listeners} {...attributes} style={{ cursor: "grab" }}>
        <span className="badge">{task.code}</span>
        <span className={`badge ${task.status}`}>{task.priority}</span>
      </div>
      <strong>{task.title}</strong>
      {task.assignee_name ? <span className="muted">Assignee: {task.assignee_name}</span> : null}
      {task.blocker ? (
        <div className="error" style={{ fontSize: "0.82rem" }}>
          Blocker: {task.blocker}
        </div>
      ) : null}
      <div style={{ fontSize: "0.82rem" }}>
        Progress: <strong>{task.actual_progress}%</strong> (Planned {task.planned_progress}%)
      </div>
      <div style={{ display: "flex", gap: "0.4rem", alignItems: "center" }}>
        <select
          aria-label={`Status for ${task.code}`}
          value={task.status}
          onChange={(e) => onStatusChange(task.id, e.target.value as TaskStatus)}
        >
          {COLUMNS.map((c) => (
            <option key={c.key} value={c.key}>
              {c.label}
            </option>
          ))}
        </select>
        <input
          type="number"
          min={0}
          max={100}
          style={{ width: "76px" }}
          aria-label={`Progress for ${task.code}`}
          defaultValue={task.actual_progress}
          onBlur={(e) => {
            const val = Math.max(0, Math.min(100, Number(e.target.value) || 0));
            if (val !== task.actual_progress) {
              onProgressChange(task.id, val);
            }
          }}
        />
      </div>
    </div>
  );
}

function KanbanColumn({
  colKey,
  label,
  tasks,
  onStatusChange,
  onProgressChange,
}: {
  colKey: TaskStatus;
  label: string;
  tasks: Task[];
  onStatusChange: (taskId: string, status: TaskStatus) => void;
  onProgressChange: (taskId: string, progress: number) => void;
}) {
  const { setNodeRef, isOver } = useDroppable({ id: colKey });
  return (
    <div
      ref={setNodeRef}
      className="kanban-col"
      style={{ outline: isOver ? "2px dashed #1f6feb" : undefined }}
    >
      <div className="row-between" style={{ marginBottom: "0.75rem" }}>
        <h3 style={{ margin: 0 }}>{label}</h3>
        <span className="badge">{tasks.length}</span>
      </div>
      {tasks.length === 0 ? <div className="kanban-empty">Drop a task here</div> : null}
      {tasks.map((task) => (
        <TaskCard
          key={task.id}
          task={task}
          onStatusChange={onStatusChange}
          onProgressChange={onProgressChange}
        />
      ))}
    </div>
  );
}

function BoardSkeleton() {
  return (
    <div className="kanban-grid" aria-busy="true" aria-label="Loading board">
      {COLUMNS.map((col) => (
        <div key={col.key} className="kanban-col">
          <div className="row-between" style={{ marginBottom: "0.75rem" }}>
            <h3 style={{ margin: 0 }}>{col.label}</h3>
          </div>
          {[0, 1].map((i) => (
            <div key={i} className="kanban-card">
              <div className="skeleton" style={{ width: "40%", height: "0.9rem" }} />
              <div className="skeleton" style={{ width: "90%", height: "1rem" }} />
              <div className="skeleton" style={{ width: "60%", height: "0.8rem" }} />
            </div>
          ))}
        </div>
      ))}
    </div>
  );
}

export function BoardPage() {
  const queryClient = useQueryClient();
  const sensors = useSensors(useSensor(PointerSensor, { activationConstraint: { distance: 6 } }));

  const projectsQuery = useQuery({
    queryKey: ["projects"],
    queryFn: () => apiFetch<Project[]>("/api/projects"),
  });
  const activeProject = projectsQuery.data?.[0];

  const tasksQuery = useQuery({
    queryKey: ["tasks", activeProject?.id ?? "all"],
    queryFn: () =>
      apiFetch<Task[]>(activeProject ? `/api/tasks?project_id=${activeProject.id}` : "/api/tasks"),
  });

  const [title, setTitle] = useState("");
  const [assignee, setAssignee] = useState("");
  const [priority, setPriority] = useState<TaskPriority>("medium");

  const invalidateAll = () => {
    void queryClient.invalidateQueries({ queryKey: ["tasks"] });
    void queryClient.invalidateQueries({ queryKey: ["overview"] });
    void queryClient.invalidateQueries({ queryKey: ["audit"] });
  };

  const createMutation = useMutation({
    mutationFn: () =>
      apiFetch<Task>("/api/tasks", {
        method: "POST",
        body: JSON.stringify({
          project_id: activeProject?.id,
          title,
          assignee_name: assignee,
          priority,
        }),
      }),
    onSuccess: () => {
      setTitle("");
      setAssignee("");
      invalidateAll();
    },
  });

  const updateMutation = useMutation({
    mutationFn: ({ id, payload }: { id: string; payload: Partial<Task> }) =>
      apiFetch<Task>(`/api/tasks/${id}`, {
        method: "PATCH",
        body: JSON.stringify(payload),
      }),
    onSuccess: invalidateAll,
  });

  function onCreate(e: FormEvent) {
    e.preventDefault();
    if (!activeProject || !title.trim()) return;
    createMutation.mutate();
  }

  function onDragEnd(event: DragEndEvent) {
    const { active, over } = event;
    if (!over) return;
    const taskId = String(active.id);
    const targetStatus = String(over.id) as TaskStatus;
    const current = tasksQuery.data?.find((t) => t.id === taskId);
    if (current && current.status !== targetStatus) {
      updateMutation.mutate({ id: taskId, payload: { status: targetStatus } });
    }
  }

  const tasks = tasksQuery.data ?? [];
  const isLoading = projectsQuery.isLoading || tasksQuery.isLoading;
  const loadError = projectsQuery.error ?? tasksQuery.error;
  const noProject = !projectsQuery.isLoading && !projectsQuery.isError && !activeProject;
  const noTasks = !isLoading && !loadError && !!activeProject && tasks.length === 0;

  return (
    <div className="stack">
      <div className="card">
        <h1>{activeProject ? `${activeProject.key} Kanban Board` : "Kanban Board"}</h1>
        <form
          onSubmit={onCreate}
          style={{ display: "grid", gridTemplateColumns: "2fr 1fr 1fr auto", gap: "0.6rem", alignItems: "end" }}
        >
          <label style={{ marginBottom: 0 }}>
            New Task Title
            <input
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="e.g. Validate OAuth token rotation in staging"
              required
            />
          </label>
          <label style={{ marginBottom: 0 }}>
            Assignee
            <input value={assignee} onChange={(e) => setAssignee(e.target.value)} placeholder="Vihanga" />
          </label>
          <label style={{ marginBottom: 0 }}>
            Priority
            <select value={priority} onChange={(e) => setPriority(e.target.value as TaskPriority)}>
              <option value="low">Low</option>
              <option value="medium">Medium</option>
              <option value="high">High</option>
              <option value="critical">Critical</option>
            </select>
          </label>
          <button type="submit" disabled={!activeProject || createMutation.isPending}>
            Add Task
          </button>
        </form>
      </div>

      {loadError ? (
        <div className="card empty-state">
          <h3>Could not load the board</h3>
          <p className="error">
            {loadError instanceof ApiError ? loadError.message : "The API did not respond."}
          </p>
          <p className="muted">The free-tier API may still be waking up (30–50s on first request).</p>
          <button
            type="button"
            onClick={() => {
              void projectsQuery.refetch();
              void tasksQuery.refetch();
            }}
          >
            Retry
          </button>
        </div>
      ) : null}

      {noProject ? (
        <div className="card empty-state">
          <h3>No project yet</h3>
          <p className="muted">
            The board shows tasks for your first project. Enable demo seeding (<code>SEED_DEMO_DATA=true</code>) or
            create a project via the API to get started.
          </p>
          <Link to="/" className="cta-link">
            Go to Overview
          </Link>
        </div>
      ) : null}

      {noTasks ? (
        <div className="card empty-state">
          <h3>No tasks on this board</h3>
          <p className="muted">
            Add your first task with the form above, or let AI propose updates from a standup transcript.
          </p>
          <Link to="/transcripts" className="cta-link">
            Try AI Standups →
          </Link>
        </div>
      ) : null}

      {isLoading && !loadError ? <BoardSkeleton /> : null}

      {!isLoading && !loadError && activeProject ? (
        <DndContext sensors={sensors} onDragEnd={onDragEnd}>
          <div className="kanban-grid">
            {COLUMNS.map((col) => (
              <KanbanColumn
                key={col.key}
                colKey={col.key}
                label={col.label}
                tasks={tasks.filter((t) => t.status === col.key)}
                onStatusChange={(id, status) => updateMutation.mutate({ id, payload: { status } })}
                onProgressChange={(id, actual_progress) =>
                  updateMutation.mutate({ id, payload: { actual_progress } })
                }
              />
            ))}
          </div>
        </DndContext>
      ) : null}
    </div>
  );
}
