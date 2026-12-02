import { useEffect, useState } from "react";
import { api, type Page } from "../../lib/api";
import { useWorkspace } from "../../lib/workspace";
import {
  Badge,
  Button,
  Card,
  EmptyState,
  ErrorBanner,
  Input,
  Spinner,
} from "../../components/ui";

type Task = {
  id: string;
  title: string;
  priority: string;
  status: string;
  due_at: string | null;
};

const STATUSES = ["open", "in_progress", "blocked", "completed"];
const NEXT: Record<string, string[]> = {
  open: ["in_progress", "blocked"],
  in_progress: ["blocked", "completed", "open"],
  blocked: ["in_progress", "open"],
  completed: [],
};

const statusColor: Record<string, string> = {
  open: "slate",
  in_progress: "indigo",
  blocked: "red",
  completed: "green",
};

export default function TasksPage() {
  const { workspaceId } = useWorkspace();
  const [items, setItems] = useState<Task[]>([]);
  const [filter, setFilter] = useState("");
  const [title, setTitle] = useState("");
  const [priority, setPriority] = useState("medium");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function load() {
    if (!workspaceId) return;
    setLoading(true);
    setError("");
    try {
      const res = await api.get<Page<Task>>(
        `/tasks?workspace_id=${workspaceId}${filter ? `&status=${filter}` : ""}`
      );
      setItems(res.items);
    } catch (e: any) {
      setError(e.detail);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, [workspaceId, filter]);

  async function create(e: React.FormEvent) {
    e.preventDefault();
    if (!workspaceId) return;
    setError("");
    try {
      await api.post(`/tasks?workspace_id=${workspaceId}`, { title, priority });
      setTitle("");
      await load();
    } catch (e: any) {
      setError(e.detail);
    }
  }

  async function changeStatus(id: string, status: string) {
    if (!workspaceId) return;
    setError("");
    try {
      await api.patch(`/tasks/${id}?workspace_id=${workspaceId}`, { status });
      await load();
    } catch (e: any) {
      setError(e.detail);
    }
  }

  return (
    <div>
      <h1 className="mb-6 text-2xl font-semibold">Tasks</h1>
      <ErrorBanner message={error} />

      <Card className="mb-6">
        <form onSubmit={create} className="flex flex-col gap-3 sm:flex-row">
          <Input
            placeholder="Task title"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            required
            className="flex-1"
          />
          <select
            value={priority}
            onChange={(e) => setPriority(e.target.value)}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            <option value="low">Low</option>
            <option value="medium">Medium</option>
            <option value="high">High</option>
          </select>
          <Button type="submit">Add task</Button>
        </form>
      </Card>

      <div className="mb-4 flex gap-2">
        <button
          onClick={() => setFilter("")}
          className={`rounded-lg px-3 py-1.5 text-sm ${!filter ? "bg-brand-600 text-white" : "bg-white border border-slate-300"}`}
        >
          All
        </button>
        {STATUSES.map((s) => (
          <button
            key={s}
            onClick={() => setFilter(s)}
            className={`rounded-lg px-3 py-1.5 text-sm capitalize ${filter === s ? "bg-brand-600 text-white" : "bg-white border border-slate-300"}`}
          >
            {s.replace("_", " ")}
          </button>
        ))}
      </div>

      {loading ? (
        <Spinner />
      ) : items.length === 0 ? (
        <EmptyState title="No tasks" hint="Create a task to get started." />
      ) : (
        <div className="space-y-2">
          {items.map((t) => (
            <Card key={t.id} className="flex items-center justify-between">
              <div>
                <p className="font-medium text-slate-800">{t.title}</p>
                <div className="mt-1 flex items-center gap-2">
                  <Badge color={statusColor[t.status]}>{t.status.replace("_", " ")}</Badge>
                  <Badge color={t.priority === "high" ? "red" : t.priority === "low" ? "slate" : "amber"}>
                    {t.priority}
                  </Badge>
                  {t.due_at && <span className="text-xs text-slate-400">Due {new Date(t.due_at).toLocaleString()}</span>}
                </div>
              </div>
              {NEXT[t.status]?.length > 0 && (
                <select
                  value=""
                  onChange={(e) => changeStatus(t.id, e.target.value)}
                  className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
                >
                  <option value="">Change status…</option>
                  {NEXT[t.status].map((s) => (
                    <option key={s} value={s}>
                      {s.replace("_", " ")}
                    </option>
                  ))}
                </select>
              )}
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}