import * as React from "react";
import { useNavigate } from "react-router-dom";
import { Terminal, Database, ArrowRight, BarChart2, Package } from "lucide-react";
import { useProjectStore } from "../store/projectStore";
import { useProjectDetails, useProjectExperiments } from "../hooks/useProjects";
import { MetricCard } from "../components/MetricCard";
import { InsightCard } from "../components/InsightCard";
import { Badge } from "../components/Badge";
import { Button } from "../components/Button";
import { Card, CardHeader, CardTitle, CardContent } from "../components/Card";
import { useAuth } from "../hooks/useAuth";
import { useWorkspaceMembers } from "../hooks/useWorkspaceMembers";
import { canOperate } from "../utils/rbac";

export const Dashboard: React.FC = () => {
  const navigate = useNavigate();
  const { user } = useAuth();
  const { selectedProjectId, selectedWorkspaceId, learnMode } = useProjectStore();
  const { details, isLoading: detailsLoading, isError: detailsError, error: detailsErrorObj } = useProjectDetails(selectedProjectId);
  const { experiments, isLoading: expLoading, isError: expError } = useProjectExperiments(selectedProjectId);
  const { members } = useWorkspaceMembers(selectedWorkspaceId ?? undefined);
  
  const currentUserMember = members.find(m => m.user_id === user?.id);
  const userCanOperate = canOperate(currentUserMember?.role);

  if (!selectedProjectId) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[50vh] space-y-4 border border-dashed border-border rounded-lg p-12 text-center bg-card/10 select-none">
        <div className="p-3 bg-primary/10 border border-primary/20 rounded-full text-primary">
          <Terminal className="h-6 w-6" />
        </div>
        <div className="space-y-1">
          <h2 className="text-sm font-semibold tracking-tight text-foreground">
            Create your first ML project
          </h2>
          <p className="text-xs text-muted-foreground max-w-xs">
            Please use the project switcher at the top left of the sidebar to select or create a project workspace.
          </p>
        </div>
      </div>
    );
  }

  if (detailsLoading) {
    return (
      <div className="space-y-6 text-left animate-pulse">
        <div className="h-10 bg-secondary rounded w-1/3" />
        <div className="grid sm:grid-cols-2 md:grid-cols-4 gap-4">
          {[...Array(4)].map((_, i) => (
            <div key={i} className="h-24 bg-secondary rounded" />
          ))}
        </div>
        <div className="grid md:grid-cols-3 gap-6">
          <div className="md:col-span-2 h-64 bg-secondary rounded" />
          <div className="h-64 bg-secondary rounded" />
        </div>
      </div>
    );
  }

  if (detailsError || !details) {
    return (
      <div className="border border-destructive/20 bg-destructive/5 p-4 rounded text-xs text-left leading-relaxed text-destructive select-none">
        <span className="font-bold font-mono text-[10px] uppercase block mb-1">
          ❌ Server Connection Lost
        </span>
        {detailsErrorObj?.message || "Failed to retrieve project details from the FastAPI server."}
      </div>
    );
  }

  const hasDataset = Boolean(details?.dataset?.path);

  // EMPTY STATE: If no dataset is configured, show prominent onboarding.
  if (!hasDataset) {
    return (
      <div className="flex flex-col items-center justify-center py-20 px-4 text-center max-w-2xl mx-auto space-y-6">
        <div className="p-4 bg-primary/10 rounded-full text-primary border border-primary/20">
          <Database className="w-10 h-10" />
        </div>
        <h1 className="text-3xl font-bold tracking-tight text-foreground">
          Welcome to {details.project_name}
        </h1>
        <p className="text-lg text-muted-foreground leading-relaxed">
          Your ML-OS project is ready. To get started, configure your dataset source and target prediction variable. We will automatically analyze your data and recommend the best path forward.
        </p>
        {userCanOperate && (
          <Button
            size="lg"
            variant="primary"
            className="mt-4 px-8 py-6 text-lg shadow-sm hover:shadow-md transition-all group"
            onClick={() => navigate("/workspace/dataset")}
          >
            Configure Dataset
            <ArrowRight className="w-5 h-5 ml-2 group-hover:translate-x-1 transition-transform" />
          </Button>
        )}
      </div>
    );
  }

  // Find latest successful experiment metric if not available from details directly
  let f1Metric = details.metrics?.f1_score !== undefined ? details.metrics.f1_score.toFixed(4) : "Unavailable";
  let accuracyMetric = details.metrics?.accuracy !== undefined ? details.metrics.accuracy.toFixed(4) : "Unavailable";
  
  // Also scan experiments to populate metrics if they exist
  const sortedExps = experiments ? [...experiments].sort((a, b) => {
    return (new Date(b.timestamp || 0).getTime()) - (new Date(a.timestamp || 0).getTime());
  }) : [];
  const latestExp = sortedExps[0];
  
  if (latestExp) {
      if (f1Metric === "Unavailable" && typeof latestExp.metrics?.f1_score === "number") {
          f1Metric = latestExp.metrics.f1_score.toFixed(4);
      }
      if (accuracyMetric === "Unavailable" && typeof latestExp.metrics?.accuracy === "number") {
          accuracyMetric = latestExp.metrics.accuracy.toFixed(4);
      }
  }
  const targetCol = details.dataset?.target || "Not Configured";
  const problemType = details.dataset?.problem_type || "Not Configured";
  const totalFeatures = details.dataset?.columns ? `${details.dataset.columns} columns` : "Not Configured";

  return (
    <div className="space-y-6 text-left">
      {/* Page Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 border-b border-border pb-4">
        <div>
          <h1 className="text-xl font-bold tracking-tight text-foreground font-sans">
            Project Overview — {details.project_name}
          </h1>
          <p className="text-xs text-muted-foreground">
            Overview of the current ML-OS active project workspace.
          </p>
        </div>
        <div className="flex items-center space-x-3">
          {userCanOperate && (
            <>
              <Button
                variant="outline"
                size="sm"
                className="text-xs"
                onClick={() => navigate("/workspace/dataset")}
              >
                <Database className="h-4 w-4 mr-1.5" />
                Data
              </Button>
              <Button
                variant="outline"
                size="sm"
                className="text-xs"
                onClick={() => navigate("/workspace/evaluate")}
              >
                <BarChart2 className="h-4 w-4 mr-1.5" />
                Evaluate
              </Button>
              <Button
                variant="primary"
                size="sm"
                className="text-xs group"
                onClick={() => navigate("/workspace/build")}
              >
                <Terminal className="h-4 w-4 mr-1.5" />
                Build Models
                <ArrowRight className="w-3 h-3 ml-1 group-hover:translate-x-1 transition-transform" />
              </Button>
            </>
          )}
        </div>
      </div>

      {/* Learn Mode Banner */}
      {learnMode && (
        <div className="bg-primary/5 border border-primary/20 p-4 rounded text-xs leading-relaxed text-muted-foreground animate-in fade-in duration-200">
          <span className="font-bold text-primary font-mono text-[10px] uppercase block mb-1">
            💡 Engineering Guide
          </span>
          ML-OS guides your ML project transparently. First, configure your raw files in the <strong>Analyze Dataset</strong> tab to scan feature types, targets, and risks. Next, inspect recommendations in the <strong>Decision Engine</strong>, run the model pipeline under <strong>Run Pipeline</strong>, and compare execution records inside the <strong>Experiments</strong> logs.
        </div>
      )}

      {/* Metric Cards Grid */}
      <div className="grid sm:grid-cols-2 md:grid-cols-4 gap-4">
        <MetricCard
          title="Validation Accuracy"
          value={accuracyMetric}
          description="Last model execution"
        />
        <MetricCard
          title="Validation F1 Score"
          value={f1Metric}
          description="Primary target optimizer metric"
        />
        <MetricCard
          title="Active Target Column"
          value={targetCol}
          description={`Task: ${problemType}`}
        />
        <MetricCard
          title="Total Features"
          value={totalFeatures}
          description={details.dataset?.path ? `Source: ${details.dataset.path.split(/[\\/]/).pop()}` : "No dataset loaded"}
        />
      </div>

      {/* Main Grid Section */}
      <div className="grid md:grid-cols-3 gap-6">
        {/* Left Side: Recent Runs & Summary */}
        <div className="md:col-span-2 space-y-6">
          {/* Recent Runs Table */}
          <Card>
            <CardHeader className="pb-3 border-b border-border/10 flex flex-row items-center justify-between">
              <CardTitle className="text-sm font-semibold tracking-tight text-foreground">Recent Training Runs</CardTitle>
              {experiments && experiments.length > 0 && (
                <Button variant="outline" size="sm" className="h-7 text-[10px]" onClick={() => navigate("/workspace/evaluate")}>
                  View All
                </Button>
              )}
            </CardHeader>
            <CardContent className="p-0">
              {expLoading ? (
                <div className="p-6 text-center text-xs text-muted-foreground">Loading experiments...</div>
              ) : expError ? (
                <div className="p-6 text-center text-xs text-destructive">Failed to load experiments.</div>
              ) : !experiments || experiments.length === 0 ? (
                <div className="p-6 text-center text-xs text-muted-foreground select-none flex flex-col items-center">
                  <Package className="w-8 h-8 mb-2 opacity-50" />
                  <p>No models have been trained yet.</p>
                  <p className="text-[10px] text-muted-foreground/60 mt-1">
                    Continue to the Build stage to train candidate estimators.
                  </p>
                </div>
              ) : (
                <div className="divide-y divide-border/50">
                  {sortedExps.slice(0, 3).map((exp) => (
                    <div key={exp.experiment_id} className="p-4 flex items-center justify-between text-xs hover:bg-muted/50 transition-colors">
                      <div className="flex items-center space-x-3">
                        <div className="p-1.5 bg-primary/10 rounded">
                          <Terminal className="h-3 w-3 text-primary" />
                        </div>
                        <div>
                          <p className="font-medium text-foreground">{exp.experiment_id.split("-")[0]}</p>
                          <p className="text-[10px] text-muted-foreground">
                            {new Date(exp.timestamp || 0).toLocaleString()}
                          </p>
                        </div>
                      </div>
                      <div className="flex items-center space-x-3">
                        {exp.selected_model ? (
                          <div className="text-right">
                            <p className="font-medium text-foreground">{exp.selected_model}</p>
                            {exp.metrics && exp.metrics.accuracy && (
                              <p className="text-[10px] text-muted-foreground">
                                Score: {typeof exp.metrics.accuracy === "number" ? exp.metrics.accuracy.toFixed(4) : exp.metrics.accuracy}
                              </p>
                            )}
                          </div>
                        ) : (
                          <span className="text-muted-foreground italic">No model</span>
                        )}
                        <Badge variant={exp.status === "completed" ? "success" : exp.status === "failed" ? "destructive" : "secondary"}>
                          {exp.status}
                        </Badge>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        </div>

        {/* Right Side: Risks & Active Profile */}
        <div className="space-y-6">
          {details.profile?.risks && details.profile.risks.length > 0 ? (
            details.profile.risks.map((risk, index) => (
              <InsightCard
                key={index}
                type="risk"
                severity="high"
                title="System Diagnostic Warning"
                whatHappened={risk}
                whyMatters="This condition could introduce statistical bias or computational instability during model fitting."
                recommendation="Review baseline parameters or apply intermediate dataset imputations."
              />
            ))
          ) : (
            <div className="p-4 border border-border rounded bg-card/20 text-xs text-muted-foreground text-center">
              No active diagnostics or risks reported.
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default Dashboard;
