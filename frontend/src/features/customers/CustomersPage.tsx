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

type Customer = {
  id: string;
  name: string;
  email: string | null;
  phone: string | null;
  archived_at: string | null;
  created_at: string;
};

const empty = { name: "", email: "", phone: "", notes: "" };

export default function CustomersPage() {
  const { workspaceId } = useWorkspace();
  const [items, setItems] = useState<Customer[]>([]);
  const [total, setTotal] = useState(0);
  const [q, setQ] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [form, setForm] = useState(empty);
  const [saving, setSaving] = useState(false);

  async function load() {
    if (!workspaceId) return;
    setLoading(true);
    setError("");
    try {
      const res = await api.get<Page<Customer>>(
        `/customers?workspace_id=${workspaceId}&q=${encodeURIComponent(q)}`
      );
      setItems(res.items);
      setTotal(res.total);
    } catch (e: any) {
      setError(e.detail);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, [workspaceId, q]);

  async function create(e: React.FormEvent) {
    e.preventDefault();
    if (!workspaceId) return;
    setSaving(true);
    setError("");
    try {
      await api.post(`/customers?workspace_id=${workspaceId}`, form);
      setForm(empty);
      await load();
    } catch (e: any) {
      setError(e.detail);
    } finally {
      setSaving(false);
    }
  }

  async function archive(id: string) {
    if (!workspaceId) return;
    try {
      await api.delete(`/customers/${id}?workspace_id=${workspaceId}`);
      await load();
    } catch (e: any) {
      setError(e.detail);
    }
  }

  return (
    <div>
      <h1 className="mb-6 text-2xl font-semibold">Customers</h1>
      <ErrorBanner message={error} />

      <Card className="mb-6">
        <form onSubmit={create} className="grid grid-cols-1 gap-3 sm:grid-cols-4">
          <Input
            placeholder="Name"
            value={form.name}
            onChange={(e) => setForm({ ...form, name: e.target.value })}
            required
          />
          <Input
            placeholder="Email"
            type="email"
            value={form.email}
            onChange={(e) => setForm({ ...form, email: e.target.value })}
          />
          <Input
            placeholder="Phone"
            value={form.phone}
            onChange={(e) => setForm({ ...form, phone: e.target.value })}
          />
          <Button type="submit" disabled={saving}>
            {saving ? "Adding…" : "Add customer"}
          </Button>
        </form>
      </Card>

      <div className="mb-4 flex items-center gap-3">
        <Input
          placeholder="Search name, email or phone…"
          value={q}
          onChange={(e) => setQ(e.target.value)}
          className="max-w-sm"
        />
        <span className="text-sm text-slate-400">{total} total</span>
      </div>

      {loading ? (
        <Spinner />
      ) : items.length === 0 ? (
        <EmptyState title="No customers yet" hint="Add your first customer above." />
      ) : (
        <Card className="overflow-x-auto p-0">
          <table className="w-full text-sm">
            <thead className="bg-slate-50 text-left text-slate-500">
              <tr>
                <th className="px-4 py-3 font-medium">Name</th>
                <th className="px-4 py-3 font-medium">Email</th>
                <th className="px-4 py-3 font-medium">Phone</th>
                <th className="px-4 py-3 font-medium">Status</th>
                <th className="px-4 py-3" />
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {items.map((c) => (
                <tr key={c.id} className="hover:bg-slate-50">
                  <td className="px-4 py-3 font-medium text-slate-800">{c.name}</td>
                  <td className="px-4 py-3 text-slate-600">{c.email || "—"}</td>
                  <td className="px-4 py-3 text-slate-600">{c.phone || "—"}</td>
                  <td className="px-4 py-3">
                    {c.archived_at ? <Badge color="amber">Archived</Badge> : <Badge color="green">Active</Badge>}
                  </td>
                  <td className="px-4 py-3 text-right">
                    {!c.archived_at && (
                      <Button variant="ghost" onClick={() => archive(c.id)}>
                        Archive
                      </Button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
    </div>
  );
}