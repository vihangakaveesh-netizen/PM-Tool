import { FormEvent, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { apiFetch, ApiError } from "../api/client";
import type { User, UserRole } from "../types";

type CreateUserForm = {
  email: string;
  password: string;
  full_name: string;
  role: UserRole;
};

export function UsersPage() {
  const queryClient = useQueryClient();
  const usersQuery = useQuery({
    queryKey: ["users"],
    queryFn: () => apiFetch<User[]>("/api/users"),
  });
  const [form, setForm] = useState<CreateUserForm>({
    email: "",
    password: "",
    full_name: "",
    role: "member",
  });
  const [error, setError] = useState<string | null>(null);

  const createUser = useMutation({
    mutationFn: (body: CreateUserForm) =>
      apiFetch<User>("/api/users", { method: "POST", body: JSON.stringify(body) }),
    onSuccess: () => {
      setForm({ email: "", password: "", full_name: "", role: "member" });
      setError(null);
      void queryClient.invalidateQueries({ queryKey: ["users"] });
    },
    onError: (err: unknown) => {
      setError(err instanceof ApiError ? err.message : "Could not create user");
    },
  });

  function onSubmit(event: FormEvent) {
    event.preventDefault();
    createUser.mutate(form);
  }

  return (
    <section className="stack">
      <div className="card">
        <h1>Users</h1>
        <p className="muted">Admin-only. Members cannot open this page.</p>
        {usersQuery.isLoading ? <p className="muted">Loading…</p> : null}
        {usersQuery.error instanceof Error ? (
          <p className="error">{usersQuery.error.message}</p>
        ) : null}
        <ul className="user-list">
          {(usersQuery.data ?? []).map((user) => (
            <li key={user.id}>
              <strong>{user.full_name}</strong>
              <span className="muted">{user.email}</span>
              <span className="badge">{user.role}</span>
            </li>
          ))}
        </ul>
      </div>
      <form className="card" onSubmit={onSubmit}>
        <h2>Create user</h2>
        <label>
          Name
          <input
            value={form.full_name}
            onChange={(event) => setForm({ ...form, full_name: event.target.value })}
            required
          />
        </label>
        <label>
          Email
          <input
            type="email"
            value={form.email}
            onChange={(event) => setForm({ ...form, email: event.target.value })}
            required
          />
        </label>
        <label>
          Password
          <input
            type="password"
            value={form.password}
            onChange={(event) => setForm({ ...form, password: event.target.value })}
            minLength={8}
            required
          />
        </label>
        <label>
          Role
          <select
            value={form.role}
            onChange={(event) => setForm({ ...form, role: event.target.value as UserRole })}
          >
            <option value="member">member</option>
            <option value="admin">admin</option>
          </select>
        </label>
        {error ? <p className="error">{error}</p> : null}
        <button type="submit" disabled={createUser.isPending}>
          {createUser.isPending ? "Creating…" : "Create"}
        </button>
      </form>
    </section>
  );
}
