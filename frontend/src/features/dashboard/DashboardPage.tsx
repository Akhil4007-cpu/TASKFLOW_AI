import { useEffect, useState } from "react";
import { api } from "../../lib/api";
import { useWorkspace } from "../../lib/workspace";
import { Card, EmptyState, ErrorBanner, Spinner } from "../../components/ui";

type Dashboard = {
  active_customers: number;
  open_tasks: number;
  overdue_tasks: number;
  upcoming_appointments: number;
};

export default function DashboardPage() {
  const { workspaceId } = useWorkspace();
  const [data, setData] = useState<Dashboard | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!workspaceId) return;
    setLoading(true);
    api
      .get<Dashboard>(`/dashboard?workspace_id=${workspaceId}`)
      .then(setData)
      .catch((e) => setError(e.detail))
      .finally(() => setLoading(false));
  }, [workspaceId]);

  const cards = [
    { label: "Active customers", value: data?.active_customers, color: "indigo" },
    { label: "Open tasks", value: data?.open_tasks, color: "amber" },
    { label: "Overdue tasks", value: data?.overdue_tasks, color: "red" },
    { label: "Upcoming appointments", value: data?.upcoming_appointments, color: "green" },
  ];

  return (
    <div>
      <h1 className="mb-6 text-2xl font-semibold">Dashboard</h1>
      <ErrorBanner message={error} />
      {loading ? (
        <Spinner />
      ) : !workspaceId ? (
        <EmptyState title="No workspace selected" hint="Create a workspace to get started." />
      ) : (
        <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {cards.map((c) => (
            <Card key={c.label}>
              <p className="text-sm text-slate-500">{c.label}</p>
              <p className="mt-2 text-3xl font-semibold text-slate-800">{c.value ?? 0}</p>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}