import { useEffect, useState } from "react";
import { api } from "../../lib/api";
import { useWorkspace } from "../../lib/workspace";
import {
  Badge,
  Button,
  Card,
  EmptyState,
  ErrorBanner,
  Spinner,
} from "../../components/ui";

type Approval = {
  id: string;
  action_type: string;
  payload_json: string;
  status: string;
  created_at: string;
  expires_at: string | null;
};

const statusColor: Record<string, string> = {
  pending: "amber",
  approved: "green",
  rejected: "red",
  expired: "slate",
};

export default function ApprovalsPage() {
  const { workspaceId } = useWorkspace();
  const [items, setItems] = useState<Approval[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function load() {
    if (!workspaceId) return;
    setLoading(true);
    setError("");
    try {
      const res = await api.get<Approval[]>(`/approvals?workspace_id=${workspaceId}`);
      setItems(res);
    } catch (e: any) {
      setError(e.detail);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, [workspaceId]);

  async function decide(id: string, decision: "approve" | "reject") {
    if (!workspaceId) return;
    setError("");
    try {
      await api.post(`/approvals/${id}/decision?workspace_id=${workspaceId}`, { decision });
      await load();
    } catch (e: any) {
      setError(e.detail);
    }
  }

  return (
    <div>
      <h1 className="mb-6 text-2xl font-semibold">Approvals</h1>
      <p className="mb-4 text-sm text-slate-500">
        Sensitive actions (bookings, sending email) wait here for a manager to approve or reject.
      </p>
      <ErrorBanner message={error} />

      {loading ? (
        <Spinner />
      ) : items.length === 0 ? (
        <EmptyState title="No approval requests" hint="Requests appear here when the assistant proposes a sensitive action." />
      ) : (
        <div className="space-y-3">
          {items.map((a) => (
            <Card key={a.id}>
              <div className="mb-2 flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <span className="font-medium text-slate-800">{a.action_type}</span>
                  <Badge color={statusColor[a.status]}>{a.status}</Badge>
                </div>
                <span className="text-xs text-slate-400">{new Date(a.created_at).toLocaleString()}</span>
              </div>
              <pre className="mb-3 overflow-x-auto rounded-lg bg-slate-50 p-3 text-xs text-slate-600">
                {a.payload_json}
              </pre>
              {a.status === "pending" && (
                <div className="flex gap-2">
                  <Button onClick={() => decide(a.id, "approve")}>Approve</Button>
                  <Button variant="danger" onClick={() => decide(a.id, "reject")}>
                    Reject
                  </Button>
                </div>
              )}
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}