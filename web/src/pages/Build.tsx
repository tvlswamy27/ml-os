import * as React from "react";
import { useNavigate } from "react-router-dom";
import { Play, Cpu, ArrowRight, CheckSquare, Square, StopCircle } from "lucide-react";
import { useQueryClient } from "@tanstack/react-query";
import { useProjectStore } from "../store/projectStore";
import { useProjectDetails, useRun, useToast } from "../hooks";
import { eventService } from "../services/eventService";
import { Timeline } from "../components/Timeline";
import type { TimelineStep } from "../components/Timeline";
import { Button } from "../components/Button";
import { Card, CardHeader, CardTitle, CardContent } from "../components/Card";
import { useAuth } from "../hooks/useAuth";
import { useWorkspaceMembers } from "../hooks/useWorkspaceMembers";
import { canOperate } from "../utils/rbac";
import { ApiRequestError } from "../services/apiClient";
import { motion } from "framer-motion";

export const Build: React.FC = () => {
  const navigate = useNavigate();
  const { user } = useAuth();
  const { selectedWorkspaceId, selectedProjectId } = useProjectStore();
  const { toast } = useToast();
  const { members } = useWorkspaceMembers(selectedWorkspaceId ?? undefined);
  
  const currentUserMember = members.find((m) => m.user_id === user?.id);
  const userCanOperate = canOperate(currentUserMember?.role);

  const queryClient = useQueryClient();
  const { details } = useProjectDetails(selectedProjectId);

  const [runId, setRunId] = React.useState<string | null>(null);
  const [currentStage, setCurrentStage] = React.useState<string | null>(null);
  const [completedStages, setCompletedStages] = React.useState<string[]>([]);
  const [failedStage, setFailedStage] = React.useState<string | null>(null);
  const [runStatus, setRunStatus] = React.useState<'idle' | 'queued' | 'running' | 'completed' | 'failed' | 'cancelled' | 'cancel_requested'>('idle');

  // Simulated UX selection for candidates
  const [selectedCandidates, setSelectedCandidates] = React.useState<Record<string, boolean>>({
    "Random Forest": true,
    "XGBoost": true,
    "Logistic Regression": false,
  });

  const { startRunMutation, cancelRunMutation, runStatus: realRunStatus } = useRun(selectedProjectId, runId);

  React.useEffect(() => {
    if (!runId || !selectedProjectId) return;
    const unsubscribe = eventService.subscribeToRunEvents(
      selectedProjectId,
      runId,
      (event) => {
        if (event.run_id !== runId) return;
        if (event.event_type === "ExecutionStarted") setRunStatus("running");
        else if (event.event_type === "StageStarted") {
          setCurrentStage(event.stage);
          setRunStatus("running");
        } else if (event.event_type === "StageCompleted") {
          setCompletedStages((prev) => [...new Set([...prev, event.stage])]);
          if (currentStage === event.stage) setCurrentStage(null);
        } else if (event.event_type === "ExecutionCompleted") {
          setRunStatus("completed");
          setCurrentStage(null);
          queryClient.invalidateQueries({ queryKey: ["projectDetails", selectedProjectId] });
        } else if (event.event_type === "ExecutionFailed") {
          const isCancelled = event.payload?.status === "CANCELLED" || event.payload?.error?.includes("cancelled");
          setRunStatus(isCancelled ? "cancelled" : "failed");
          setCurrentStage(null);
          queryClient.invalidateQueries({ queryKey: ["projectDetails", selectedProjectId] });
        }
      },
      (errorMsg) => toast(errorMsg, "error")
    );
    return () => unsubscribe();
  }, [runId, selectedProjectId, queryClient, currentStage, toast]);

  React.useEffect(() => {
    if (realRunStatus) {
      const targetStatus = realRunStatus.status;
      const targetCompleted = realRunStatus.completed_stages || [];
      const targetFailed = realRunStatus.failed_stage || null;
      const timer = setTimeout(() => {
        if (targetStatus) setRunStatus((prev) => (prev !== targetStatus ? (targetStatus as any) : prev));
        setCompletedStages((prev) => JSON.stringify(prev) !== JSON.stringify(targetCompleted) ? targetCompleted : prev);
        setFailedStage((prev) => (prev !== targetFailed ? targetFailed : prev));
      }, 0);
      return () => clearTimeout(timer);
    }
  }, [realRunStatus]);

  if (!selectedProjectId) {
    return (
      <div className="flex flex-col items-center justify-center py-20 text-center text-muted-foreground">
        Select a project from the top navigation to continue.
      </div>
    );
  }

  const handleStartRun = async () => {
    if (!details?.dataset?.path) {
      toast("Please configure and analyze a dataset first.", "error");
      return;
    }
    setCompletedStages([]);
    setFailedStage(null);
    setCurrentStage(null);
    setRunStatus("queued");
    try {
      const resp = await startRunMutation.mutateAsync({
        datasetPath: details.dataset.path,
        targetColumn: details.dataset.target || undefined,
      });
      setRunId(resp.run_id);
    } catch (err: any) {
      setRunStatus("idle");
      if (err instanceof ApiRequestError) toast(err.message, "error");
      else toast(err.message || "Failed to start pipeline run", "error");
    }
  };

  const handleCancelRun = async () => {
    if (!runId) return;
    try {
      setRunStatus("cancel_requested");
      await cancelRunMutation.mutateAsync();
    } catch (err: any) {
      if (err instanceof ApiRequestError) toast(err.message, "error");
      else toast(err.message || "Failed to cancel run", "error");
    }
  };

  const getStageStatus = (stageId: string): "completed" | "active" | "waiting" | "failed" => {
    if (failedStage === stageId) return "failed";
    if (completedStages.includes(stageId)) return "completed";
    if (currentStage === stageId) return "active";
    return "waiting";
  };

  const steps: TimelineStep[] = [
    { id: "Analysis", title: "Preparing data", status: getStageStatus("Analysis") },
    { id: "Intelligence", title: "Preprocessing", status: getStageStatus("Intelligence") },
    { id: "Decision", title: "Training candidates", status: getStageStatus("Decision") },
    { id: "AutoML Search", title: "Cross-validation", status: getStageStatus("AutoML Search") },
    { id: "Evaluation", title: "Selecting best model", status: getStageStatus("Evaluation") },
  ];

  const isRunning = ["queued", "running", "cancel_requested"].includes(runStatus);

  const candidates = [
    { name: "Random Forest", rating: "★★★★★", why: "Works well with mixed feature types and can capture nonlinear relationships.", recommended: true },
    { name: "XGBoost", rating: "★★★★☆", why: "Strong candidate for structured/tabular data.", recommended: true },
    { name: "Logistic Regression", rating: "★★★☆☆", why: "Provides a simple and interpretable benchmark.", recommended: false },
  ];

  const numSelected = Object.values(selectedCandidates).filter(Boolean).length;

  return (
    <div className="max-w-5xl mx-auto space-y-10 select-none pb-12">
      {/* Header */}
      <div className="space-y-3 text-center">
        <h1 className="text-4xl font-bold tracking-tight text-foreground">Build Models</h1>
        <p className="text-lg text-muted-foreground max-w-2xl mx-auto">
          ML-OS recommends these models for your problem. You decide which ones to train.
        </p>
      </div>

      <div className="grid md:grid-cols-2 gap-10">
        {/* Left Side: Recommendations and Selection */}
        <div className="space-y-6">
          <h3 className="text-xl font-bold text-foreground">Recommended models</h3>
          
          <div className="space-y-4">
            {candidates.map((c) => (
              <div key={c.name} className="flex flex-col p-6 border border-border rounded-xl bg-card shadow-sm transition-colors relative overflow-hidden">
                {c.recommended && (
                  <div className="absolute top-0 right-0 bg-primary/10 text-primary text-xs font-bold px-3 py-1 rounded-bl-lg">
                    Recommended
                  </div>
                )}
                
                <div className="mb-1 text-primary tracking-widest">{c.rating}</div>
                <h4 className="text-lg font-bold text-foreground mb-2">{c.name}</h4>
                
                <p className="text-sm text-foreground/80 leading-relaxed mb-6">
                  <span className="font-semibold">Why: </span>{c.why}
                </p>
                
                <div className="mt-auto pt-4 border-t border-border">
                  <button 
                    className="flex items-center space-x-3 cursor-pointer w-full text-left"
                    onClick={() => !isRunning && setSelectedCandidates(prev => ({...prev, [c.name]: !prev[c.name]}))}
                    disabled={isRunning}
                  >
                    {selectedCandidates[c.name] ? (
                      <CheckSquare className="w-5 h-5 text-primary" />
                    ) : (
                      <Square className="w-5 h-5 text-muted-foreground" />
                    )}
                    <span className={`font-bold ${selectedCandidates[c.name] ? "text-primary" : "text-foreground"}`}>
                      {selectedCandidates[c.name] ? "Selected" : "Select"}
                    </span>
                  </button>
                </div>
              </div>
            ))}
          </div>

          {!isRunning && runStatus !== "completed" && (
            <div className="bg-secondary/30 border border-border/50 rounded-xl p-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
              <div>
                <p className="font-medium text-foreground">ML-OS recommends {candidates.filter(c => c.recommended).length} candidates.</p>
                <p className="text-sm text-muted-foreground">You selected {numSelected}.</p>
              </div>
              {userCanOperate && (
                <Button 
                  variant="primary" 
                  size="lg" 
                  onClick={handleStartRun} 
                  className="shadow-sm group shrink-0"
                  disabled={numSelected === 0}
                >
                  <Play className="h-5 w-5 mr-2" />
                  Start Training
                </Button>
              )}
            </div>
          )}
        </div>

        {/* Right Side: Execution Status */}
        <div className="space-y-6">
          <h3 className="text-xl font-bold text-foreground">Training Progress</h3>
          
          <Card className="border-border shadow-sm rounded-xl">
            <CardHeader className="bg-secondary/20 border-b border-border pb-4">
              <CardTitle className="text-lg flex items-center justify-between">
                <span>Building your models</span>
                {runStatus === "running" && (
                  <span className="text-xs font-bold text-primary bg-primary/10 px-2 py-1 rounded border border-primary/20 animate-pulse uppercase tracking-wider">
                    Executing
                  </span>
                )}
              </CardTitle>
            </CardHeader>
            <CardContent className="p-8">
              {runStatus === "idle" ? (
                <div className="py-16 text-center text-muted-foreground flex flex-col items-center">
                  <Cpu className="w-12 h-12 mb-4 opacity-30" />
                  <p>Ready to build.</p>
                  <p className="text-sm mt-1">Select candidates and click Start Training.</p>
                </div>
              ) : (
                <Timeline steps={steps} />
              )}
              
              {isRunning && userCanOperate && (
                <div className="mt-8 pt-6 border-t border-border">
                  <Button
                    variant="outline"
                    onClick={handleCancelRun}
                    disabled={runStatus === "cancel_requested"}
                    className="w-full text-destructive hover:bg-destructive/10"
                  >
                    <StopCircle className="h-4 w-4 mr-2" />
                    {runStatus === "cancel_requested" ? "Cancelling..." : "Stop Training"}
                  </Button>
                </div>
              )}
            </CardContent>
          </Card>

          {/* Results Summary */}
          {runStatus === "completed" && (
            <motion.div 
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
              className="p-6 rounded-xl bg-primary/5 border border-primary/20"
            >
              <h3 className="text-xl font-bold text-primary mb-2">Training complete</h3>
              <p className="text-foreground leading-relaxed mb-6">
                {numSelected} models trained successfully. Let's compare their performance.
              </p>
              <Button
                size="lg"
                variant="primary"
                className="w-full shadow-sm group"
                onClick={() => navigate("/workspace/evaluate")}
              >
                View Training Results
                <ArrowRight className="w-5 h-5 ml-2 group-hover:translate-x-1 transition-transform" />
              </Button>
            </motion.div>
          )}

          {runStatus === "failed" && (
            <motion.div 
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
              className="p-6 rounded-xl bg-destructive/5 border border-destructive/20"
            >
              <h3 className="font-bold text-destructive mb-2">Execution Failed</h3>
              <p className="text-sm text-destructive/80 font-mono break-words">
                {realRunStatus?.error || startRunMutation.error?.message}
              </p>
            </motion.div>
          )}
        </div>
      </div>
    </div>
  );
};

export default Build;
