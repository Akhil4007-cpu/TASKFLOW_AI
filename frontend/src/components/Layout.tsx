import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { useAuth } from "../lib/auth";
import { useWorkspace } from "../lib/workspace";
import { Button } from "./ui";

const NAV = [
  { to: "/", label: "Dashboard", end: true },
  { to: "/customers", label: "Customers" },
  { to: "/tasks", label: "Tasks" },
  { to: "/appointments", label: "Appointments" },
  { to: "/assistant", label: "AI Assistant" },
  { to: "/approvals", label: "Approvals" },
  { to: "/activity", label: "Activity" },
];

export default function Layout() {
  const { user, logout } = useAuth();
  const { workspaceId, setWorkspaceId } = useWorkspace();
  const navigate = useNavigate();
  const role = user?.memberships.find((m) => m.workspace_id === workspaceId)?.role;

  function doLogout() {
    logout();
    navigate("/login");
  }

  return (
    <div className="flex h-full">
      <aside className="flex w-64 flex-col border-r border-slate-200 bg-white">
        <div className="flex items-center gap-2 px-5 py-5">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-brand-600 font-bold text-white">
            T
          </div>
          <div>
            <p className="text-sm font-semibold leading-tight">TASKFLOW AI</p>
            <p className="text-xs text-slate-400">Business Operations</p>
          </div>
        </div>

        <div className="px-4 pb-4">
          <label className="text-xs font-medium text-slate-400">Workspace</label>
          <select
            value={workspaceId ?? ""}
            onChange={(e) => setWorkspaceId(e.target.value)}
            className="mt-1 w-full rounded-lg border border-slate-300 px-2 py-1.5 text-sm"
          >
            {user?.memberships.map((m) => (
              <option key={m.workspace_id} value={m.workspace_id}>
                {m.workspace_name} ({m.role})
              </option>
            ))}
          </select>
        </div>

        <nav className="flex-1 space-y-1 px-3">
          {NAV.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              className={({ isActive }) =>
                `block rounded-lg px-3 py-2 text-sm font-medium transition ${
                  isActive
                    ? "bg-brand-50 text-brand-700"
                    : "text-slate-600 hover:bg-slate-100"
                }`
              }
            >
              {item.label}
            </NavLink>
          ))}
        </nav>

        <div className="border-t border-slate-200 p-4">
          <p className="truncate text-sm font-medium">{user?.name}</p>
          <p className="truncate text-xs text-slate-400">{user?.email}</p>
          {role && <p className="mt-1 text-xs text-slate-400">Role: {role}</p>}
          <Button variant="secondary" className="mt-3 w-full" onClick={doLogout}>
            Log out
          </Button>
        </div>
      </aside>

      <main className="flex-1 overflow-y-auto p-8">
        <Outlet />
      </main>
    </div>
  );
}