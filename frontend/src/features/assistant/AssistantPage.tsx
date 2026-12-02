import { useState } from "react";
import { api } from "../../lib/api";
import { useWorkspace } from "../../lib/workspace";
import { Badge, Button, Card, ErrorBanner, Input } from "../../components/ui";

type ToolCall = {
  tool_name: string;
  outcome: string;
  duration_ms: number | null;
  validated_arguments: Record<string, unknown> | null;
};
type AssistantResponse = {
  run_id: string;
  status: string;
  reply: string;
  tool_calls: ToolCall[];
  approval_id: string | null;
  needs_approval: boolean;
};

const SUGGESTIONS = [
  "Show overdue tasks",
  "Give me a summary",
  "Find customers named Acme",
  "Check availability tomorrow",
];

export default function AssistantPage() {
  const { workspaceId } = useWorkspace();
  const [message, setMessage] = useState("");
  const [thread, setThread] = useState<AssistantResponse[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function send(text: string) {
    if (!workspaceId || !text.trim()) return;
    setBusy(true);
    setError("");
    try {
      const res = await api.post<AssistantResponse>("/assistant/runs", {
        workspace_id: workspaceId,
        message: text,
      });
      setThread((t) => [res, ...t]);
      setMessage("");
    } catch (e: any) {
      setError(e.detail);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div>
      <h1 className="mb-6 text-2xl font-semibold">AI Assistant</h1>
      <p className="mb-4 text-sm text-slate-500">
        Ask in plain English. The assistant can only use permission-checked tools; sensitive actions
        require approval.
      </p>
      <ErrorBanner message={error} />

      <Card className="mb-6">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            send(message);
          }}
          className="flex gap-2"
        >
          <Input
            placeholder="e.g. Find customers named Acme"
            value={message}
            onChange={(e) => setMessage(e.target.value)}
            className="flex-1"
          />
          <Button type="submit" disabled={busy}>
            {busy ? "Thinking…" : "Send"}
          </Button>
        </form>
        <div className="mt-3 flex flex-wrap gap-2">
          {SUGGESTIONS.map((s) => (
            <button
              key={s}
              onClick={() => send(s)}
              className="rounded-full border border-slate-300 px-3 py-1 text-xs text-slate-600 hover:bg-slate-100"
            >
              {s}
            </button>
          ))}
        </div>
      </Card>

      {thread.length === 0 ? (
        <p className="text-sm text-slate-400">No messages yet. Try a suggestion above.</p>
      ) : (
        <div className="space-y-3">
          {thread.map((r) => (
            <Card key={r.run_id}>
              <div className="mb-2 flex items-center gap-2">
                <Badge color={r.status === "needs_approval" ? "amber" : r.status === "failed" ? "red" : "green"}>
                  {r.status}
                </Badge>
                {r.tool_calls.map((t, i) => (
                  <span key={i} className="text-xs text-slate-400">
                    {t.tool_name} · {t.outcome}
                  </span>
                ))}
              </div>
              <p className="whitespace-pre-wrap text-sm text-slate-700">{r.reply}</p>
              {r.needs_approval && r.approval_id && (
                <p className="mt-2 text-xs text-amber-600">
                  Approval requested: {r.approval_id} — review it on the Approvals page.
                </p>
              )}
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}