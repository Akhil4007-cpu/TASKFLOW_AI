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

type Customer = { id: string; name: string };
type Appointment = {
  id: string;
  customer_id: string;
  starts_at: string;
  ends_at: string;
  status: string;
  service: string | null;
};

export default function AppointmentsPage() {
  const { workspaceId } = useWorkspace();
  const [items, setItems] = useState<Appointment[]>([]);
  const [customers, setCustomers] = useState<Customer[]>([]);
  const [form, setForm] = useState({ customer_id: "", starts_at: "", ends_at: "", service: "" });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [availability, setAvailability] = useState<string>("");

  async function load() {
    if (!workspaceId) return;
    setLoading(true);
    setError("");
    try {
      const [appts, custs] = await Promise.all([
        api.get<Page<Appointment>>(`/appointments?workspace_id=${workspaceId}`),
        api.get<Page<Customer>>(`/customers?workspace_id=${workspaceId}`),
      ]);
      setItems(appts.items);
      setCustomers(custs.items);
    } catch (e: any) {
      setError(e.detail);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, [workspaceId]);

  async function checkAvailability() {
    if (!workspaceId || !form.starts_at || !form.ends_at) {
      setAvailability("Enter start and end time to check.");
      return;
    }
    setError("");
    try {
      const res = await api.post<{ available: boolean; conflicts: number }>(
        `/appointments/check-availability?workspace_id=${workspaceId}`,
        { starts_at: form.starts_at, ends_at: form.ends_at }
      );
      setAvailability(res.available ? "Available" : `Unavailable (${res.conflicts} conflict)`);
    } catch (e: any) {
      setError(e.detail);
    }
  }

  async function create(e: React.FormEvent) {
    e.preventDefault();
    if (!workspaceId) return;
    setError("");
    try {
      await api.post(`/appointments?workspace_id=${workspaceId}`, {
        customer_id: form.customer_id,
        starts_at: form.starts_at,
        ends_at: form.ends_at,
        service: form.service || null,
      });
      setForm({ customer_id: "", starts_at: "", ends_at: "", service: "" });
      setAvailability("");
      await load();
    } catch (e: any) {
      setError(e.detail);
    }
  }

  return (
    <div>
      <h1 className="mb-6 text-2xl font-semibold">Appointments</h1>
      <ErrorBanner message={error} />

      <Card className="mb-6">
        <form onSubmit={create} className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-5">
          <select
            value={form.customer_id}
            onChange={(e) => setForm({ ...form, customer_id: e.target.value })}
            required
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            <option value="">Select customer</option>
            {customers.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name}
              </option>
            ))}
          </select>
          <Input
            type="datetime-local"
            value={form.starts_at}
            onChange={(e) => setForm({ ...form, starts_at: e.target.value })}
            required
          />
          <Input
            type="datetime-local"
            value={form.ends_at}
            onChange={(e) => setForm({ ...form, ends_at: e.target.value })}
            required
          />
          <Input
            placeholder="Service (optional)"
            value={form.service}
            onChange={(e) => setForm({ ...form, service: e.target.value })}
          />
          <div className="flex gap-2">
            <Button type="button" variant="secondary" onClick={checkAvailability}>
              Check
            </Button>
            <Button type="submit">Book</Button>
          </div>
        </form>
        {availability && <p className="mt-2 text-sm text-slate-500">{availability}</p>}
      </Card>

      {loading ? (
        <Spinner />
      ) : items.length === 0 ? (
        <EmptyState title="No appointments" hint="Book your first appointment above." />
      ) : (
        <div className="space-y-2">
          {items.map((a) => (
            <Card key={a.id} className="flex items-center justify-between">
              <div>
                <p className="font-medium text-slate-800">
                  {customers.find((c) => c.id === a.customer_id)?.name || "Customer"}
                </p>
                <p className="text-sm text-slate-500">
                  {new Date(a.starts_at).toLocaleString()} → {new Date(a.ends_at).toLocaleTimeString()}
                  {a.service ? ` · ${a.service}` : ""}
                </p>
              </div>
              <Badge color={a.status === "cancelled" ? "red" : a.status === "completed" ? "slate" : "green"}>
                {a.status}
              </Badge>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}