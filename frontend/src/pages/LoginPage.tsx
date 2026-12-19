import { FormEvent, useEffect, useState } from "react";
import { Navigate, useLocation } from "react-router-dom";

import { ApiError } from "../api/client";
import { useAuth } from "../auth/auth-context";

const DEMO_EMAIL = import.meta.env.VITE_DEMO_EMAIL || "admin@pm-tool.local";
const DEMO_PASSWORD = import.meta.env.VITE_DEMO_PASSWORD || "changeme";

export function LoginPage() {
  const { user, loading, login } = useAuth();
  const location = useLocation();
  const from = (location.state as { from?: string } | null)?.from ?? "/";
  const [email, setEmail] = useState(DEMO_EMAIL);
  const [password, setPassword] = useState(DEMO_PASSWORD);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [slowWake, setSlowWake] = useState(false);

  useEffect(() => {
    if (!submitting) {
      setSlowWake(false);
      return;
    }
    const timer = window.setTimeout(() => setSlowWake(true), 2500);
    return () => window.clearTimeout(timer);
  }, [submitting]);

  if (!loading && user) {
    return <Navigate to={from} replace />;
  }

  async function signIn(loginEmail: string, loginPassword: string) {
    setError(null);
    setSubmitting(true);
    try {
      await login(loginEmail, loginPassword);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Login failed");
    } finally {
      setSubmitting(false);
    }
  }

  function onSubmit(event: FormEvent) {
    event.preventDefault();
    void signIn(email, password);
  }

  function onDemoLogin() {
    setEmail(DEMO_EMAIL);
    setPassword(DEMO_PASSWORD);
    void signIn(DEMO_EMAIL, DEMO_PASSWORD);
  }

  return (
    <div className="page-center">
      <form className="card auth-card" onSubmit={onSubmit}>
        <h1>PM Tool</h1>
        <p className="muted">AI standup assistant &amp; human-in-the-loop release tracker.</p>

        <div className="demo-box">
          <button
            type="button"
            className="success demo-button"
            onClick={onDemoLogin}
            disabled={submitting}
          >
            {submitting ? "Signing in…" : "1-Click Demo Admin Login"}
          </button>
          <p className="muted" style={{ fontSize: "0.8rem", margin: "0.4rem 0 0" }}>
            Demo environment with seeded sample data. Signs in as <strong>{DEMO_EMAIL}</strong>.
          </p>
        </div>

        <div className="divider">
          <span>or sign in manually</span>
        </div>

        <label>
          Email
          <input
            type="email"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            autoComplete="username"
            required
          />
        </label>
        <label>
          Password
          <input
            type="password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            autoComplete="current-password"
            required
          />
        </label>
        {error ? <p className="error">{error}</p> : null}
        {slowWake ? (
          <p className="muted" style={{ fontSize: "0.85rem" }}>
            Waking up free-tier Render API (first request may take 30–50s)...
          </p>
        ) : null}
        <button type="submit" disabled={submitting}>
          {submitting ? "Signing in…" : "Sign in"}
        </button>
      </form>
    </div>
  );
}
