import * as React from "react";
import { useNavigate, useLocation } from "react-router-dom";
import { 
  FolderDot,
  LogOut
} from "lucide-react";
import { motion } from "framer-motion";
import { useProjectStore } from "../store/projectStore";
import { useAuth } from "../hooks/useAuth";
import { useWorkspaces } from "../hooks/useWorkspaces";
import { useProjects, useProjectDetails, useProjectExperiments } from "../hooks/useProjects";
import { WorkflowNav } from "../components/WorkflowNav";
import { Button } from "../components/Button";

interface AppShellProps {
  children: React.ReactNode;
}

export const AppShell: React.FC<AppShellProps> = ({ children }) => {
  const { 
    selectedWorkspaceId, 
    setSelectedWorkspaceId, 
    selectedProjectId, 
    setSelectedProjectId, 
  } = useProjectStore();
  
  const { user, logoutMutation } = useAuth();
  const { workspaces } = useWorkspaces();
  const { projects } = useProjects(selectedWorkspaceId);
  const { details } = useProjectDetails(selectedProjectId);
  const { experiments } = useProjectExperiments(selectedProjectId);

  const navigate = useNavigate();
  const location = useLocation();

  React.useEffect(() => {
    if (workspaces.length > 0) {
      if (selectedWorkspaceId === null || !workspaces.some(w => w.id === selectedWorkspaceId)) {
        setSelectedWorkspaceId(workspaces[0].id);
      }
    }
  }, [workspaces, selectedWorkspaceId, setSelectedWorkspaceId]);

  const prevWorkspaceIdRef = React.useRef(selectedWorkspaceId);

  React.useEffect(() => {
    if (prevWorkspaceIdRef.current !== selectedWorkspaceId) {
      setSelectedProjectId(null);
      prevWorkspaceIdRef.current = selectedWorkspaceId;
    }
  }, [selectedWorkspaceId, setSelectedProjectId]);

  React.useEffect(() => {
    if (projects.length > 0 && selectedProjectId === null) {
      setSelectedProjectId(projects[0].id);
    }
  }, [projects, selectedProjectId, setSelectedProjectId]);

  const hasDataset = Boolean(details?.dataset);
  const hasAnalysis = Boolean(details?.profile || (details?.decisions && details.decisions.length > 0) || (details?.recommendations && details.recommendations.length > 0));
  const hasModels = Boolean(experiments && experiments.length > 0);

  return (
    <div className="min-h-screen bg-background text-foreground flex flex-col font-sans">
      {/* Top Header */}
      <header className="h-14 flex items-center justify-between border-b border-border bg-card px-4 md:px-6 sticky top-0 z-30 shadow-sm">
        <div className="flex items-center space-x-6">
          {/* Logo */}
          <div 
            className="flex items-center space-x-2 cursor-pointer hover:opacity-80 transition-opacity"
            onClick={() => {
              setSelectedProjectId(null);
              navigate("/workspace");
            }}
          >
            <div className="w-8 h-8 rounded bg-primary/10 flex items-center justify-center border border-primary/20 text-primary">
              <FolderDot className="h-5 w-5" />
            </div>
            <span className="font-bold tracking-tight text-lg text-foreground">
              ML<span className="text-primary">-OS</span>
            </span>
          </div>

          {/* Vertical Divider */}
          <div className="h-6 w-px bg-border hidden md:block" />

          {/* Project Context */}
          <div className="hidden md:flex items-center space-x-2">
            {selectedProjectId && details && location.pathname !== "/workspace" && (
              <>
                <span className="text-xs text-muted-foreground font-medium">Project:</span>
                <span className="text-sm font-semibold text-foreground bg-secondary/30 px-2 py-0.5 rounded border border-border/50">
                  {details.project_name}
                </span>
              </>
            )}
          </div>
        </div>

        {/* Right side - User menu */}
        <div className="flex items-center space-x-4">
          <div className="hidden md:flex flex-col items-end mr-2">
            <span className="text-sm font-medium text-foreground leading-none">{user?.email || "ML Engineer"}</span>
            <span className="text-[10px] text-primary uppercase tracking-wider font-bold mt-1">Active Session</span>
          </div>
          <Button
            variant="ghost"
            size="sm"
            className="text-muted-foreground hover:text-destructive h-9 px-3 border border-border hover:border-destructive/30"
            disabled={logoutMutation.isPending}
            onClick={async () => {
              await logoutMutation.mutateAsync();
              navigate("/login");
            }}
          >
            <LogOut className="w-4 h-4 mr-2" />
            {logoutMutation.isPending ? "Logging out..." : "Logout"}
          </Button>
        </div>
      </header>

      {/* Workflow Navigation */}
      {selectedProjectId && location.pathname !== "/workspace" && (
        <WorkflowNav 
          hasDataset={hasDataset} 
          hasAnalysis={hasAnalysis} 
          hasModels={hasModels} 
        />
      )}

      {/* Main Content Area */}
      <main className="flex-1 overflow-y-auto p-4 md:p-8">
        <motion.div
          key={location.pathname}
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.2 }}
          className="max-w-6xl mx-auto space-y-8"
        >
          {children}
        </motion.div>
      </main>
    </div>
  );
};
