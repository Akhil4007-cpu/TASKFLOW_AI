import { useEffect, useState } from "react";
import { api } from "../../lib/api";
import { useWorkspace } from "../../lib/workspace";
import { Badge, Card, EmptyState, ErrorBanner, Spinner } from "../../components/ui";

type Activity = {
  id: string;
  actor_user_id: string | null;
  event_type: string;
  target_type: string | null;
  target_id: string | null;
  outcome: string;
  correlation_id: string | null;
  created_at: string;
};

export default function ActivityPage() {
  const { workspaceId } = useWorkspace();
  const [items, setItems] = useState<Activity[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!workspaceId) return;
    setLoading(true);
    api
      .get<Activity[]>(`/activity?workspace_id=${workspaceId}`)
      .then(setItems)
      .catch((e) => setError(e.detail))
      .finally(() => setLoading(false));
  }, [workspaceId]);

  return (
    <div>
      <h1 className="mb-6 text-2xl font-semibold">Activity & Audit</h1>
      <p className="mb-4 text-sm text-slate-500">
        Who did what, when, and whether AI was involved.
      </p>
      <ErrorBanner message={error} />

      {loading ? (
        <Spinner />
      ) : items.length === 0 ? (
        <EmptyState title="No activity yet" />
      ) : (
        <Card className="p-0">
          <ul className="divide-y divide-slate-100">
            {items.map((e) => (
              <li key={e.id} className="flex items-center justify-between px-4 py-3 text-sm">
                <div>
                  <span className="font-medium text-slate-800">{e.event_type}</span>
                  {e.target_type && (
                    <span className="ml-2 text-slate-400">
                      {e.target_type}
                      {e.target_id ? ` #${e.target_id.slice(0, 8)}` : ""}
                    </span>
                  )}
                </div>
                <div className="flex items-center gap-3">
                  <Badge color={e.outcome === "success" ? "green" : e.outcome === "failed" ? "red" : "slate"}>
                    {e.outcome}
                  </Badge>
                  <span className="text-xs text-slate-400">{new Date(e.created_at).toLocaleString()}</span>
                </div>
              </li>
            ))}
          </ul>
        </Card>
      )}
    </div>
  );
}