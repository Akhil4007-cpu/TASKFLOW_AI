import { useState } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import { ProtectedRoute } from "./components/ProtectedRoute";
import { Button, Card, ErrorBanner, Input } from "./components/ui";
import AuthPage from "./features/auth/AuthPage";
import DashboardPage from "./features/dashboard/DashboardPage";
import CustomersPage from "./features/customers/CustomersPage";
import TasksPage from "./features/tasks/TasksPage";
import AppointmentsPage from "./features/appointments/AppointmentsPage";
import AssistantPage from "./features/assistant/AssistantPage";
import ApprovalsPage from "./features/approvals/ApprovalsPage";
import ActivityPage from "./features/analytics/ActivityPage";
import { useAuth } from "./lib/auth";
import { api } from "./lib/api";

function WorkspaceGate({ children }: { children: React.ReactNode }) {
  const { user, refresh } = useAuth();
  const [name, setName] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function create(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      await api.post("/workspaces", { name, timezone: "UTC" });
      await refresh();
    } catch (err: any) {
      setError(err.detail || "Could not create workspace");
    } finally {
      setBusy(false);
    }
  }

  if (user && user.memberships.length === 0) {
    return (
      <div className="flex h-full items-center justify-center bg-slate-100 p-6">
        <Card className="w-full max-w-md">
          <h1 className="mb-2 text-xl font-semibold">Create your workspace</h1>
          <p className="mb-4 text-sm text-slate-500">
            A workspace keeps your business data separate and secure.
          </p>
          <ErrorBanner message={error} />
          <form onSubmit={create} className="flex gap-2">
            <Input placeholder="Business name" value={name} onChange={(e) => setName(e.target.value)} required />
            <Button type="submit" disabled={busy}>
              {busy ? "Creating…" : "Create"}
            </Button>
          </form>
        </Card>
      </div>
    );
  }
  return <>{children}</>;
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<AuthPage />} />
      <Route
        element={
          <ProtectedRoute>
            <WorkspaceGate>
              <Layout />
            </WorkspaceGate>
          </ProtectedRoute>
        }
      >
        <Route path="/" element={<DashboardPage />} />
        <Route path="/customers" element={<CustomersPage />} />
        <Route path="/tasks" element={<TasksPage />} />
        <Route path="/appointments" element={<AppointmentsPage />} />
        <Route path="/assistant" element={<AssistantPage />} />
        <Route path="/approvals" element={<ApprovalsPage />} />
        <Route path="/activity" element={<ActivityPage />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}