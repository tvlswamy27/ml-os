import * as React from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { Check, Circle, Dot } from "lucide-react";

interface WorkflowNavProps {
  hasDataset: boolean;
  hasAnalysis: boolean;
  hasModels: boolean;
}

export const WorkflowNav: React.FC<WorkflowNavProps> = ({ hasDataset, hasAnalysis, hasModels }) => {
  const location = useLocation();
  const navigate = useNavigate();

  const stages = [
    { id: "dataset", label: "Dataset", path: "/workspace/dataset", isComplete: hasDataset },
    { id: "analyze", label: "Analyze", path: "/workspace/analyze", isComplete: hasAnalysis },
    { id: "build", label: "Build", path: "/workspace/build", isComplete: hasModels },
    { id: "evaluate", label: "Evaluate", path: "/workspace/evaluate", isComplete: false },
    { id: "artifacts", label: "Artifacts", path: "/workspace/artifacts", isComplete: false },
  ];

  return (
    <div className="border-b border-border bg-card shadow-sm">
      <div className="flex items-center px-6 h-12 overflow-x-auto">
        {stages.map((stage, index) => {
          const isActive = location.pathname === stage.path;
          const StateIcon = isActive ? Dot : stage.isComplete ? Check : Circle;
          
          return (
            <React.Fragment key={stage.id}>
              <button
                onClick={() => navigate(stage.path)}
                className={`flex items-center space-x-2 text-sm font-medium transition-colors whitespace-nowrap ${
                  isActive 
                    ? "text-primary" 
                    : stage.isComplete 
                      ? "text-green-600 hover:text-green-700 font-semibold" 
                      : "text-muted-foreground hover:text-foreground"
                }`}
              >
                <div className={`flex items-center justify-center w-5 h-5 rounded-full border ${
                  isActive ? "border-primary bg-primary/10 text-primary" : 
                  stage.isComplete ? "border-green-600 bg-green-600 text-white" : 
                  "border-muted-foreground text-transparent"
                }`}>
                  {isActive ? <div className="w-2 h-2 rounded-full bg-primary" /> : <StateIcon className="w-3 h-3" />}
                </div>
                <span>{stage.label}</span>
              </button>
              
              {index < stages.length - 1 && (
                <div className={`w-8 mx-3 border-t-2 ${stage.isComplete ? "border-green-600" : "border-border"}`} />
              )}
            </React.Fragment>
          );
        })}
      </div>
    </div>
  );
};
