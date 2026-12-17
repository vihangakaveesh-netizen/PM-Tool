import { useAuth } from "../auth/auth-context";

export function HomePage() {
  const { user } = useAuth();

  return (
    <section className="card">
      <h1>Welcome, {user?.full_name}</h1>
      <p className="muted">
        Transcript review, boards, and reports will land here. Auth and roles are in
        place.
      </p>
    </section>
  );
}
