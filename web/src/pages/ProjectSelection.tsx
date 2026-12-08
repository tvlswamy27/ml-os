import * as React from "react";
import { useNavigate } from "react-router-dom";
import { FolderDot, Plus, ChevronRight, FolderOpen, Loader2 } from "lucide-react";
import { motion } from "framer-motion";
import { useProjectStore } from "../store/projectStore";
import { useProjects } from "../hooks/useProjects";
import { Button } from "../components/Button";
import { Input } from "../components/Input";
import { apiClient } from "../services/apiClient";

export const ProjectSelection: React.FC = () => {
  const navigate = useNavigate();
  const { selectedWorkspaceId, setSelectedProjectId } = useProjectStore();
  const { projects, isLoading, createProjectMutation } = useProjects(selectedWorkspaceId);

  const [mode, setMode] = React.useState<"select" | "new" | "existing">("select");
  const [problemDescription, setProblemDescription] = React.useState("");
  const [projectName, setProjectName] = React.useState("");
  const [hasEditedName, setHasEditedName] = React.useState(false);

  const handleStartNew = async () => {
    if (!problemDescription.trim() || !projectName.trim()) return;
    try {
      // Use the project name, and generate a path slug
      const pName = projectName.trim();
      const projectPath = pName.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/(^-|-$)+/g, "");
      
      const newProject = await createProjectMutation.mutateAsync({
        projectName: pName,
        projectPath,
      });
      
      setSelectedProjectId(newProject.id);
      navigate("/workspace/dataset");
    } catch (err) {
      console.error("Failed to create project", err);
    }
  };

  const handleOpenExisting = (projectId: number) => {
    setSelectedProjectId(projectId);
    navigate("/workspace/dataset"); // We can navigate to dataset, the WorkflowNav will let them jump forward if needed
  };

  const handleSuggestName = async () => {
    if (!problemDescription.trim() || hasEditedName) return;
    try {
      const response = await apiClient.post<{suggested_name: string}>("/api/projects/suggest-name", { problem_statement: problemDescription });
      if (response && response.suggested_name) {
        setProjectName(response.suggested_name);
      }
    } catch (err) {
      console.error("Failed to suggest name", err);
    }
  };

  return (
    <div className="flex flex-col items-center justify-center min-h-[70vh] py-12 px-4 select-none">
      <motion.div 
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        className="max-w-2xl w-full space-y-12"
      >
        <div className="text-center space-y-3">
          <h1 className="text-4xl font-bold tracking-tight text-foreground font-sans">
            Good to see you.
          </h1>
          <p className="text-xl text-muted-foreground font-medium">
            What would you like to work on?
          </p>
        </div>

        {mode === "select" && (
          <div className="grid md:grid-cols-2 gap-6">
            <button 
              onClick={() => setMode("new")}
              className="flex flex-col items-center justify-center p-10 bg-card rounded-xl border border-border shadow-sm hover:shadow-md hover:border-primary/50 transition-all group"
            >
              <div className="w-16 h-16 rounded-full bg-primary/10 flex items-center justify-center mb-6 group-hover:scale-105 transition-transform">
                <Plus className="w-8 h-8 text-primary" />
              </div>
              <h3 className="text-xl font-bold text-foreground mb-2">Start a New Project</h3>
              <p className="text-sm text-muted-foreground text-center">
                Define a problem and let ML-OS guide you to a solution.
              </p>
            </button>

            <button 
              onClick={() => setMode("existing")}
              className="flex flex-col items-center justify-center p-10 bg-card rounded-xl border border-border shadow-sm hover:shadow-md hover:border-primary/50 transition-all group"
            >
              <div className="w-16 h-16 rounded-full bg-secondary flex items-center justify-center mb-6 group-hover:scale-105 transition-transform">
                <FolderOpen className="w-8 h-8 text-foreground" />
              </div>
              <h3 className="text-xl font-bold text-foreground mb-2">Open Existing Project</h3>
              <p className="text-sm text-muted-foreground text-center">
                Continue working on an existing ML-OS workflow.
              </p>
            </button>
          </div>
        )}

        {mode === "new" && (
          <motion.div 
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            className="bg-card p-8 rounded-xl border border-border shadow-sm max-w-xl mx-auto"
          >
            <button 
              onClick={() => setMode("select")}
              className="text-sm text-muted-foreground hover:text-foreground mb-6 flex items-center"
            >
              ← Back
            </button>
            <h3 className="text-2xl font-bold text-foreground mb-2">What problem are you trying to solve?</h3>
            <p className="text-muted-foreground mb-6">
              Tell ML-OS what you want to predict or analyze. We'll use this to guide the rest of the workflow.
            </p>
            
            <div className="space-y-6">
              <div className="space-y-4">
                <div>
                  <label className="text-sm font-bold text-foreground mb-1 block">Tell me about your project</label>
                  <Input
                    autoFocus
                    value={problemDescription}
                    onChange={(e) => {
                      setProblemDescription(e.target.value);
                    }}
                    onBlur={handleSuggestName}
                    placeholder="e.g. Predict whether a customer will churn"
                    className="w-full text-lg py-6 bg-background"
                  />
                </div>
                <div>
                  <label className="text-sm font-bold text-foreground mb-1 block">Project Name</label>
                  <Input
                    value={projectName}
                    onChange={(e) => {
                      setProjectName(e.target.value);
                      setHasEditedName(true);
                    }}
                    placeholder="e.g. Customer Churn Prediction"
                    className="w-full text-base py-5 bg-background"
                    onKeyDown={(e) => {
                      if (e.key === 'Enter') {
                        handleStartNew();
                      }
                    }}
                  />
                </div>
              </div>
              <Button 
                variant="primary" 
                size="lg" 
                className="w-full text-base py-6"
                disabled={!problemDescription.trim() || !projectName.trim() || createProjectMutation.isPending}
                onClick={handleStartNew}
              >
                {createProjectMutation.isPending ? (
                  <div className="flex items-center">
                    <Loader2 className="w-5 h-5 mr-2 animate-spin" />
                    Creating Workspace...
                  </div>
                ) : (
                  <div className="flex items-center">
                    Continue to Dataset
                    <ChevronRight className="w-5 h-5 ml-2" />
                  </div>
                )}
              </Button>
            </div>
          </motion.div>
        )}

        {mode === "existing" && (
          <motion.div 
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            className="bg-card rounded-xl border border-border shadow-sm max-w-2xl mx-auto overflow-hidden"
          >
            <div className="p-6 border-b border-border flex items-center justify-between bg-secondary/20">
              <div className="flex items-center">
                <button 
                  onClick={() => setMode("select")}
                  className="text-sm text-muted-foreground hover:text-foreground mr-4"
                >
                  ← Back
                </button>
                <h3 className="text-xl font-bold text-foreground">Your Projects</h3>
              </div>
            </div>
            
            <div className="divide-y divide-border/50 max-h-[60vh] overflow-y-auto">
              {isLoading ? (
                <div className="p-12 text-center text-muted-foreground">
                  <Loader2 className="w-8 h-8 animate-spin mx-auto mb-4" />
                  Loading projects...
                </div>
              ) : projects.length === 0 ? (
                <div className="p-12 text-center text-muted-foreground">
                  No existing projects found.
                </div>
              ) : (
                projects.map((project) => (
                  <div 
                    key={project.id}
                    className="p-6 hover:bg-secondary/20 transition-colors flex flex-col sm:flex-row sm:items-center justify-between gap-4"
                  >
                    <div>
                      <h4 className="text-lg font-bold text-foreground flex items-center">
                        <FolderDot className="w-5 h-5 mr-2 text-primary" />
                        {project.project_name}
                      </h4>
                      <p className="text-sm text-muted-foreground mt-1">
                        Created {new Date(project.created_at).toLocaleDateString()}
                      </p>
                    </div>
                    <Button 
                      variant="outline" 
                      onClick={() => handleOpenExisting(project.id)}
                    >
                      Continue Project
                    </Button>
                  </div>
                ))
              )}
            </div>
          </motion.div>
        )}
      </motion.div>
    </div>
  );
};
