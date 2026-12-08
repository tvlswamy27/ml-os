import * as React from "react";
import { useNavigate } from "react-router-dom";
import { CheckCircle2, ChevronRight, UploadCloud } from "lucide-react";
import { motion } from "framer-motion";
import { useProjectStore } from "../store/projectStore";
import { useProjectDetails } from "../hooks/useProjects";
import { useAnalyzeProject } from "../hooks/useProjectAnalysis";
import { Button } from "../components/Button";
import { Input } from "../components/Input";
import { Card, CardContent } from "../components/Card";
import { useToast } from "../hooks/useToast";
import { apiClient, ApiRequestError } from "../services/apiClient";
import { useAuth } from "../hooks/useAuth";
import { useWorkspaceMembers } from "../hooks/useWorkspaceMembers";
import { canOperate } from "../utils/rbac";

export const Dataset: React.FC = () => {
  const navigate = useNavigate();
  const { user } = useAuth();
  const { selectedProjectId, selectedWorkspaceId } = useProjectStore();
  const { members } = useWorkspaceMembers(selectedWorkspaceId ?? undefined);
  
  const currentUserMember = members.find((m) => m.user_id === user?.id);
  const userCanOperate = canOperate(currentUserMember?.role);

  const { toast } = useToast();
  const { details } = useProjectDetails(selectedProjectId);
  const { analyzeMutation } = useAnalyzeProject(selectedProjectId);

  const [datasetPath, setDatasetPath] = React.useState("");
  const [targetColumn, setTargetColumn] = React.useState("");
  const [analysisComplete, setAnalysisComplete] = React.useState(false);
  const [selectedFile, setSelectedFile] = React.useState<File | null>(null);
  const [isUploading, setIsUploading] = React.useState(false);

  React.useEffect(() => {
    if (details?.dataset) {
      setDatasetPath(details.dataset.path || "");
      setTargetColumn(details.dataset.target || "");
      if (details.dataset.rows > 0) {
        setAnalysisComplete(true);
      }
    }
  }, [details]);

  const handleAnalyze = async () => {
    if (!selectedFile && !datasetPath) {
      toast("Please select a dataset file", "error");
      return;
    }
    
    let pathForAnalysis = datasetPath;
    
    try {
      if (selectedFile) {
        setIsUploading(true);
        const formData = new FormData();
        formData.append("file", selectedFile);
        
        const uploadResult = await apiClient.upload<{ dataset_path: string }>(`/api/projects/${selectedProjectId}/dataset/upload`, formData);
        pathForAnalysis = uploadResult.dataset_path;
        setDatasetPath(pathForAnalysis);
        setIsUploading(false);
      }

      await analyzeMutation.mutateAsync({
        datasetPath: pathForAnalysis,
        targetColumn: targetColumn || undefined,
      });
      toast("Dataset analyzed successfully.", "success");
      setAnalysisComplete(true);
      navigate("/workspace/analyze");
    } catch (err: any) {
      setIsUploading(false);
      if (err instanceof ApiRequestError) {
        toast(err.message, "error");
      } else {
        toast(err.message || "Failed to analyze dataset", "error");
      }
    }
  };

  if (!selectedProjectId) {
    return (
      <div className="flex flex-col items-center justify-center py-20 text-center text-muted-foreground">
        Select a project from the top navigation to continue.
      </div>
    );
  }

  return (
    <div className="max-w-3xl mx-auto space-y-8 select-none">
      <div className="space-y-3 text-center">
        <h1 className="text-4xl font-bold tracking-tight text-foreground">Let's understand your data.</h1>
        <p className="text-lg text-muted-foreground max-w-2xl mx-auto">
          Provide your dataset and target variable. ML-OS will scan and profile the data.
        </p>
      </div>

      <Card className="border-border shadow-sm rounded-xl overflow-hidden">
        <CardContent className="p-8 space-y-6">
          <div className="flex flex-col space-y-8">
            <div className="space-y-3">
              <label className="text-sm font-bold text-foreground">
                Dataset File <span className="text-primary">*</span>
              </label>
              <label
                htmlFor="file-upload"
                className={`flex flex-col items-center justify-center w-full h-36 border-2 border-dashed rounded-lg cursor-pointer transition-colors ${
                  selectedFile
                    ? "border-primary bg-primary/5"
                    : "border-border hover:border-primary/50 hover:bg-muted/50 bg-background"
                } ${(!userCanOperate || analyzeMutation.isPending || isUploading) ? "opacity-50 cursor-not-allowed" : ""}`}
              >
                <div className="flex flex-col items-center justify-center pt-5 pb-6">
                  <UploadCloud className="w-10 h-10 mb-4 text-muted-foreground" />
                  {selectedFile ? (
                    <>
                      <p className="mb-2 text-sm font-semibold text-primary">
                        Selected: {selectedFile.name}
                      </p>
                      <p className="text-xs text-muted-foreground">
                        Click to change file
                      </p>
                    </>
                  ) : (
                    <>
                      <p className="mb-2 text-sm text-muted-foreground">
                        <span className="font-semibold text-foreground">Click to upload</span> or drag and drop
                      </p>
                      <p className="text-xs text-muted-foreground">CSV or Parquet files</p>
                    </>
                  )}
                </div>
                <input
                  id="file-upload"
                  type="file"
                  accept=".csv,.parquet"
                  className="hidden"
                  onChange={(e) => {
                    const file = e.target.files?.[0];
                    if (file) {
                      setSelectedFile(file);
                      setAnalysisComplete(false); // Reset if changed
                    }
                  }}
                  disabled={!userCanOperate || analyzeMutation.isPending || isUploading}
                />
              </label>
              {(datasetPath && !selectedFile) && (
                <p className="text-sm text-muted-foreground mt-2">
                  Current file: <span className="font-medium text-foreground">{datasetPath}</span>
                </p>
              )}
            </div>
            
            <div className="space-y-3">
              <label className="text-sm font-bold text-foreground">
                Target Column (Optional)
              </label>
              <Input
                value={targetColumn}
                onChange={(e) => {
                  setTargetColumn(e.target.value);
                  setAnalysisComplete(false);
                }}
                placeholder="e.g. Churn"
                className="w-full text-base py-5 bg-background"
                disabled={!userCanOperate || analyzeMutation.isPending}
              />
              <p className="text-xs text-muted-foreground">
                Leave blank for unsupervised tasks.
              </p>
            </div>
          </div>

          {!analysisComplete && (
            <div className="flex justify-end pt-4">
              {userCanOperate && (
                <Button
                  size="lg"
                  variant="primary"
                  className="w-full sm:w-auto px-8"
                  onClick={handleAnalyze}
                  disabled={analyzeMutation.isPending || isUploading || (!datasetPath && !selectedFile)}
                >
                  {isUploading ? (
                    "Uploading..."
                  ) : analyzeMutation.isPending ? (
                    "Analyzing Dataset..."
                  ) : (
                    "Analyze Dataset"
                  )}
                </Button>
              )}
            </div>
          )}
        </CardContent>
      </Card>

      {analysisComplete && details?.dataset && (
        <motion.div 
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          className="space-y-6"
        >
          <div className="bg-card rounded-xl border border-border shadow-sm p-8 space-y-6">
            <div className="flex items-center space-x-3 border-b border-border pb-4">
              <CheckCircle2 className="w-6 h-6 text-success" />
              <h3 className="text-xl font-bold text-foreground">Dataset analyzed successfully</h3>
            </div>
            
            <div className="grid sm:grid-cols-3 gap-6">
              <div>
                <p className="text-sm text-muted-foreground font-bold uppercase tracking-wider mb-1">Rows</p>
                <p className="text-2xl font-bold text-foreground">{details.dataset.rows.toLocaleString()}</p>
              </div>
              <div>
                <p className="text-sm text-muted-foreground font-bold uppercase tracking-wider mb-1">Columns</p>
                <p className="text-2xl font-bold text-foreground">{details.dataset.columns}</p>
              </div>
              <div>
                <p className="text-sm text-muted-foreground font-bold uppercase tracking-wider mb-1">Target</p>
                <p className="text-2xl font-bold text-foreground">{details.dataset.target || "None"}</p>
              </div>
            </div>

            {details.profile?.risks && details.profile.risks.length > 0 && (
              <div className="pt-4 border-t border-border">
                <h4 className="text-sm font-bold text-foreground mb-3">Key observations:</h4>
                <ul className="space-y-2">
                  {details.profile.risks.map((risk, idx) => (
                    <li key={idx} className="flex items-start text-sm text-muted-foreground">
                      <span className="w-1.5 h-1.5 rounded-full bg-primary mt-1.5 mr-3 shrink-0" />
                      {risk}
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>

          <div className="bg-secondary/30 rounded-xl border border-border/50 p-6 flex flex-col sm:flex-row sm:items-center justify-between gap-6">
            <div>
              <h4 className="text-sm font-bold text-primary mb-1 uppercase tracking-wider">ML-OS Recommends</h4>
              <p className="text-foreground">
                Before building models, we recommend handling missing values and reviewing the class distribution in the Analyze stage.
              </p>
            </div>
            <Button
              size="lg"
              variant="primary"
              className="shrink-0"
              onClick={() => navigate("/workspace/analyze")}
            >
              Continue to Analyze
              <ChevronRight className="w-5 h-5 ml-2" />
            </Button>
          </div>
        </motion.div>
      )}
    </div>
  );
};
export default Dataset;
