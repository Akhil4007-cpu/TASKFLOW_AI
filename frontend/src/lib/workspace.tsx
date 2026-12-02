import {
  createContext,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";
import { useAuth } from "./auth";

type WorkspaceContextValue = {
  workspaceId: string | null;
  setWorkspaceId: (id: string) => void;
};

const WorkspaceContext = createContext<WorkspaceContextValue>(null as any);
const WS_KEY = "taskflow_workspace";

export function WorkspaceProvider({ children }: { children: ReactNode }) {
  const { user } = useAuth();
  const [workspaceId, setWorkspaceIdState] = useState<string | null>(
    localStorage.getItem(WS_KEY)
  );

  function setWorkspaceId(id: string) {
    localStorage.setItem(WS_KEY, id);
    setWorkspaceIdState(id);
  }

  useEffect(() => {
    if (!user) return;
    const valid = user.memberships.some((m) => m.workspace_id === workspaceId);
    if (!valid && user.memberships.length > 0) {
      setWorkspaceId(user.memberships[0].workspace_id);
    }
  }, [user, workspaceId]);

  return (
    <WorkspaceContext.Provider value={{ workspaceId, setWorkspaceId }}>
      {children}
    </WorkspaceContext.Provider>
  );
}

export function useWorkspace() {
  return useContext(WorkspaceContext);
}