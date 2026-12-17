import { NavLink, Outlet } from "react-router-dom";

import { useAuth } from "../auth/auth-context";

export function AppShell() {
  const { user, logout, hasRole } = useAuth();

  return (
    <div className="shell">
      <header className="topbar">
        <strong>PM Tool</strong>
        <nav>
          <NavLink to="/" end>
            Overview
          </NavLink>
          <NavLink to="/board">Kanban Board</NavLink>
          <NavLink to="/transcripts">AI Standups</NavLink>
          <NavLink to="/audit">Audit Log</NavLink>
          {hasRole("admin") ? <NavLink to="/users">Users</NavLink> : null}
        </nav>
        <div className="topbar-user">
          <span>
            {user?.full_name} <span className="muted">({user?.role})</span>
          </span>
          <button type="button" className="ghost" onClick={() => void logout()}>
            Sign out
          </button>
        </div>
      </header>
      <main className="content">
        <Outlet />
      </main>
    </div>
  );
}
