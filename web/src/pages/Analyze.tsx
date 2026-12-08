import * as React from "react";
import { useNavigate } from "react-router-dom";
import { CheckCircle2, AlertTriangle, Search, ChevronRight } from "lucide-react";
import { useProjectStore } from "../store/projectStore";
import { useProjectDetails } from "../hooks/useProjects";
import { useAnalyzeProject } from "../hooks/useProjectAnalysis";
import { Button } from "../components/Button";
import { Card, CardContent } from "../components/Card";
import type { Recommendation } from "../types";
import { useAuth } from "../hooks/useAuth";
import { useWorkspaceMembers } from "../hooks/useWorkspaceMembers";
import { canOperate } from "../utils/rbac";
import { motion } from "framer-motion";

export const Analyze: React.FC = () => {
  const navigate = useNavigate();
  const { user } = useAuth();
  const { selectedProjectId, selectedWorkspaceId } = useProjectStore();
  const { members } = useWorkspaceMembers(selectedWorkspaceId ?? undefined);
  
  const currentUserMember = members.find((m) => m.user_id === user?.id);
  const userCanOperate = canOperate(currentUserMember?.role);

  const { details, isLoading: detailsLoading } = useProjectDetails(selectedProjectId);
  const { analysisReport } = useAnalyzeProject(selectedProjectId);

  if (!selectedProjectId) {
    return (
      <div className="flex flex-col items-center justify-center py-20 text-center text-muted-foreground">
        Select a project from the top navigation to continue.
      </div>
    );
  }

  const recommendations = analysisReport?.recommendations || details?.recommendations || ([] as Recommendation[]);
  const datasetSummary = analysisReport?.dataset_summary || details?.dataset || null;
  const risks = details?.profile?.risks || [];

  if (detailsLoading) {
    return (
      <div className="flex flex-col items-center justify-center py-20 space-y-4">
        <div className="h-8 w-8 animate-spin rounded-full border-4 border-primary border-t-transparent" />
        <span className="text-muted-foreground">Loading analysis results...</span>
      </div>
    );
  }

  if (!datasetSummary) {
    return (
      <div className="max-w-2xl mx-auto mt-12 text-center p-8 bg-card border border-border rounded-xl shadow-sm">
        <Search className="w-12 h-12 text-muted-foreground mx-auto mb-4" />
        <h2 className="text-xl font-bold text-foreground mb-2">No Analysis Found</h2>
        <p className="text-muted-foreground mb-6">
          You need to configure and analyze a dataset before viewing this page.
        </p>
        <Button onClick={() => navigate("/workspace/dataset")} variant="primary">
          Configure Dataset
        </Button>
      </div>
    );
  }

  const hasRisks = risks.length > 0;

  return (
    <div className="max-w-4xl mx-auto space-y-10 select-none pb-12">
      {/* Page Header */}
      <div className="space-y-3 text-center">
        <h1 className="text-4xl font-bold tracking-tight text-foreground">Dataset Analysis</h1>
        <p className="text-lg text-muted-foreground max-w-2xl mx-auto">
          Here is what ML-OS found in your dataset.
        </p>
      </div>

      <div className="space-y-6">
        <h3 className="text-xl font-bold text-foreground">What ML-OS found</h3>
        
        <div className="grid sm:grid-cols-2 gap-6">
          <Card className="border-border shadow-sm rounded-xl">
            <CardContent className="p-6 space-y-2">
              <h4 className="text-sm font-bold text-muted-foreground uppercase tracking-wider">Data Quality</h4>
              {hasRisks ? (
                <div className="flex items-center text-warning font-bold text-lg">
                  <AlertTriangle className="w-5 h-5 mr-2" />
                  Needs attention
                </div>
              ) : (
                <div className="flex items-center text-success font-bold text-lg">
                  <CheckCircle2 className="w-5 h-5 mr-2" />
                  Good
                </div>
              )}
              <p className="text-sm text-foreground/80 mt-2">
                {hasRisks ? "There are a few issues that need to be resolved before training." : "Your dataset is clean and ready for modeling."}
              </p>
            </CardContent>
          </Card>

          <Card className="border-border shadow-sm rounded-xl">
            <CardContent className="p-6 space-y-2">
              <h4 className="text-sm font-bold text-muted-foreground uppercase tracking-wider">Target Variable</h4>
              <div className="font-bold text-lg text-foreground">
                {(datasetSummary as any).target || "Unsupervised"}
              </div>
              <p className="text-sm text-foreground/80 mt-2">
                Task type identified as: {details?.profile?.problem_type || "Unknown"}
              </p>
            </CardContent>
          </Card>
        </div>

        <Card className="border-border shadow-sm rounded-xl">
          <CardContent className="p-6 space-y-4">
            <h4 className="text-sm font-bold text-muted-foreground uppercase tracking-wider">Important Observations</h4>
            {hasRisks ? (
              <ul className="space-y-3">
                {risks.map((risk, idx) => (
                  <li key={idx} className="flex items-start text-foreground">
                    <span className="w-1.5 h-1.5 rounded-full bg-warning mt-2 mr-3 shrink-0" />
                    {risk}
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-foreground">No critical issues were observed in the dataset.</p>
            )}
          </CardContent>
        </Card>
      </div>

      <motion.div 
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.1 }}
        className="space-y-6 pt-6 border-t border-border"
      >
        <h3 className="text-xl font-bold text-foreground">ML-OS Recommendations</h3>
        
        <div className="space-y-4">
          {recommendations.length > 0 ? (
            recommendations.map((rec, index) => (
              <div key={index} className="bg-primary/5 border border-primary/20 rounded-xl p-6">
                <h4 className="font-bold text-primary mb-2">We recommend: {rec.title}</h4>
                <div className="text-foreground/90 leading-relaxed">
                  <span className="font-semibold block mb-1">Why: </span>
                  {rec.description?.includes(" - ") ? (
                    <div className="space-y-1">
                      <p>{rec.description.split(" - ")[0]}</p>
                      <ul className="list-disc pl-5 space-y-1 mt-2">
                        {rec.description.split(" - ").slice(1).map((item: string, i: number) => (
                          <li key={i}>{item.trim()}</li>
                        ))}
                      </ul>
                    </div>
                  ) : (
                    <p>{rec.description || "No description provided."}</p>
                  )}
                </div>
              </div>
            ))
          ) : (
            <div className="bg-secondary/30 border border-border rounded-xl p-6">
              <h4 className="font-bold text-foreground mb-2">Proceed with baseline</h4>
              <p className="text-foreground/90 leading-relaxed">
                <span className="font-semibold">Why: </span>The dataset is well-structured. We recommend proceeding directly to candidate model evaluation.
              </p>
            </div>
          )}
        </div>
      </motion.div>

      <div className="flex justify-end pt-8">
        {userCanOperate && (
          <Button
            size="lg"
            variant="primary"
            className="px-8 shadow-sm hover:shadow-md transition-all group rounded-full text-base"
            onClick={() => navigate("/workspace/build")}
          >
            Continue to Build
            <ChevronRight className="w-5 h-5 ml-2 group-hover:translate-x-1 transition-transform" />
          </Button>
        )}
      </div>
    </div>
  );
};

export default Analyze;
