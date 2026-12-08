import * as React from "react";
import { useNavigate } from "react-router-dom";
import { Award, CheckCircle2, ChevronRight, Scale } from "lucide-react";
import { useProjectStore } from "../store/projectStore";
import { useProjectExperiments } from "../hooks/useProjects";
import { Badge } from "../components/Badge";
import { Card } from "../components/Card";
import { Button } from "../components/Button";
import { useAuth } from "../hooks/useAuth";
import { useWorkspaceMembers } from "../hooks/useWorkspaceMembers";
import { canOperate } from "../utils/rbac";
import { motion } from "framer-motion";

export const Evaluate: React.FC = () => {
  const navigate = useNavigate();
  const { user } = useAuth();
  const { selectedProjectId, selectedWorkspaceId } = useProjectStore();
  const { members } = useWorkspaceMembers(selectedWorkspaceId ?? undefined);
  
  const currentUserMember = members.find((m) => m.user_id === user?.id);
  const userCanOperate = canOperate(currentUserMember?.role);

  const { experiments, isLoading, isError } = useProjectExperiments(selectedProjectId);

  const [chosenModel, setChosenModel] = React.useState<string | null>(null);

  const latestExp = React.useMemo(() => {
    if (!experiments || experiments.length === 0) return null;
    const sorted = [...experiments].sort((a, b) => {
      const tA = a.timestamp ? new Date(a.timestamp).getTime() : 0;
      const tB = b.timestamp ? new Date(b.timestamp).getTime() : 0;
      return tB - tA;
    });
    return sorted[0];
  }, [experiments]);

  if (!selectedProjectId) {
    return (
      <div className="flex flex-col items-center justify-center py-20 text-center text-muted-foreground">
        Select a project from the top navigation to continue.
      </div>
    );
  }

  if (isLoading) {
    return (
      <div className="flex flex-col items-center justify-center py-20 space-y-4">
        <div className="h-8 w-8 animate-spin rounded-full border-4 border-primary border-t-transparent" />
        <span className="text-muted-foreground">Loading evaluation results...</span>
      </div>
    );
  }

  if (isError || !latestExp || !latestExp.candidate_trials || latestExp.candidate_trials.length === 0) {
    return (
      <div className="max-w-2xl mx-auto mt-12 text-center p-8 bg-card border border-border rounded-xl shadow-sm">
        <Scale className="w-12 h-12 text-muted-foreground mx-auto mb-4" />
        <h2 className="text-xl font-bold text-foreground mb-2">No Evaluations Found</h2>
        <p className="text-muted-foreground mb-6">
          You need to train models in the Build stage before evaluating them.
        </p>
        <Button onClick={() => navigate("/workspace/build")} variant="primary">
          Go to Build
        </Button>
      </div>
    );
  }

  const trials = [...latestExp.candidate_trials].sort((a, b) => a.rank - b.rank);
  const recommendedModel = latestExp.selected_model;

  return (
    <div className="max-w-4xl mx-auto space-y-10 select-none pb-12">
      <div className="space-y-3 text-center">
        <h1 className="text-4xl font-bold tracking-tight text-foreground">Evaluate Models</h1>
        <p className="text-lg text-muted-foreground max-w-2xl mx-auto">
          Compare the performance of your candidate models and choose the one to deploy.
        </p>
      </div>

      <div className="space-y-6">
        <h3 className="text-xl font-bold text-foreground">Model comparison</h3>
        <Card className="border-border shadow-sm rounded-xl overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="bg-secondary/30 text-muted-foreground text-xs uppercase tracking-wider border-b border-border">
                <tr>
                  <th className="px-6 py-4 font-bold">Model</th>
                  <th className="px-6 py-4 font-bold">Score ({trials[0]?.metric || "Metric"})</th>
                  <th className="px-6 py-4 font-bold">Stability (CV Std)</th>
                  <th className="px-6 py-4 font-bold">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border/50 bg-card">
                {trials.map((trial) => {
                  const isFailed = trial.status === "FAILED";
                  let stability = "High";
                  if (trial.cv_std !== undefined) {
                      if (trial.cv_std > 0.1) stability = "Low";
                      else if (trial.cv_std > 0.05) stability = "Medium";
                  }

                  return (
                    <tr key={trial.trial_id} className="hover:bg-secondary/10 transition-colors">
                      <td className="px-6 py-4">
                        <div className="font-bold text-foreground text-base">
                          {trial.model_name}
                        </div>
                      </td>
                      <td className="px-6 py-4 font-mono font-bold text-primary">
                        {isFailed ? "-" : trial.score.toFixed(4)}
                      </td>
                      <td className="px-6 py-4">
                        {isFailed ? "-" : (
                          <Badge variant={stability === "High" ? "success" : stability === "Medium" ? "warning" : "destructive"}>
                            {stability}
                          </Badge>
                        )}
                      </td>
                      <td className="px-6 py-4 text-muted-foreground">
                        {isFailed ? "Failed" : "Trained"}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </Card>
      </div>

      <div className="space-y-6">
        <h3 className="text-xl font-bold text-foreground">ML-OS Recommends</h3>
        <motion.div 
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          className="bg-primary/5 border border-primary/20 rounded-xl p-8"
        >
          <div className="flex items-center space-x-3 mb-4 text-primary">
            <Award className="w-8 h-8" />
            <h2 className="text-3xl font-bold">{recommendedModel || trials[0]?.model_name || "Best Model"}</h2>
          </div>
          <p className="text-foreground/90 text-lg leading-relaxed">
            "{recommendedModel} achieved the strongest overall performance while maintaining good stability across validation folds. It provides the best trade-off between predictive power and generalization."
          </p>
        </motion.div>
      </div>

      <div className="space-y-6 pt-6 border-t border-border">
        <h3 className="text-xl font-bold text-foreground">Choose your model</h3>
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {trials.filter(t => t.status !== "FAILED").map(trial => (
            <div 
              key={trial.model_name}
              onClick={() => userCanOperate && setChosenModel(trial.model_name)}
              className={`p-6 rounded-xl border-2 cursor-pointer transition-all ${
                chosenModel === trial.model_name 
                  ? "border-primary bg-primary/5 shadow-md" 
                  : "border-border bg-card hover:border-primary/50"
              }`}
            >
              <div className="flex items-center justify-between mb-2">
                <span className="font-bold text-foreground">{trial.model_name}</span>
                {chosenModel === trial.model_name && <CheckCircle2 className="w-5 h-5 text-primary" />}
              </div>
              <p className="text-sm text-muted-foreground">Score: {trial.score.toFixed(4)}</p>
            </div>
          ))}
        </div>
      </div>

      <div className="flex justify-end pt-8">
        {userCanOperate && (
          <Button
            size="lg"
            variant="primary"
            className="px-10 shadow-sm hover:shadow-md transition-all group rounded-full text-base"
            disabled={!chosenModel}
            onClick={() => navigate("/workspace/artifacts")}
          >
            Continue to Artifacts
            <ChevronRight className="w-5 h-5 ml-2 group-hover:translate-x-1 transition-transform" />
          </Button>
        )}
      </div>
    </div>
  );
};

export default Evaluate;
