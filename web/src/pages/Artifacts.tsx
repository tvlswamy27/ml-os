import * as React from "react";
import { useNavigate } from "react-router-dom";
import {
  Package,
  Download,
  FileCode,
  FileJson,
  Database,
  CheckCircle2,
  Home
} from "lucide-react";
import { useProjectStore } from "../store/projectStore";
import { useProjectArtifacts } from "../hooks";
import { useToast } from "../hooks/useToast";
import { Card, CardContent } from "../components/Card";
import { Button } from "../components/Button";
import { motion } from "framer-motion";

export const Artifacts: React.FC = () => {
  const navigate = useNavigate();
  const { selectedProjectId, setSelectedProjectId } = useProjectStore();
  const { toast } = useToast();
  
  const { artifacts, isLoading, isError, downloadArtifactMutation } = useProjectArtifacts(selectedProjectId);

  if (!selectedProjectId) {
    return (
      <div className="flex flex-col items-center justify-center py-20 text-center text-muted-foreground">
        Select a project from the top navigation to continue.
      </div>
    );
  }

  const handleDownload = (path: string, name: string) => {
    toast(`Downloading ${name}...`, "info");
    downloadArtifactMutation.mutate(
      { path, name },
      {
        onError: (err: any) => toast(err.message || "Download failed", "error")
      }
    );
  };

  const handleFinish = () => {
    setSelectedProjectId(null);
    navigate("/workspace");
  };

  const getIconForType = (type: string) => {
    switch(type) {
      case 'model': return <Package className="w-6 h-6 text-primary" />;
      case 'pipeline': return <FileCode className="w-6 h-6 text-blue-500" />;
      case 'metrics': return <FileJson className="w-6 h-6 text-green-500" />;
      case 'dataset': return <Database className="w-6 h-6 text-orange-500" />;
      default: return <Package className="w-6 h-6 text-muted-foreground" />;
    }
  };

  return (
    <div className="max-w-4xl mx-auto space-y-10 select-none pb-12">
      <div className="space-y-4 text-center">
        <div className="inline-flex items-center justify-center p-4 bg-success/10 rounded-full mb-2">
          <CheckCircle2 className="w-12 h-12 text-success" />
        </div>
        <h1 className="text-4xl font-bold tracking-tight text-foreground">Your model is ready.</h1>
        <p className="text-xl text-muted-foreground max-w-2xl mx-auto">
          Here are your deployment artifacts. Download them to integrate the model into your application.
        </p>
      </div>

      <div className="mt-8">
        {isLoading ? (
          <div className="flex justify-center items-center py-20">
            <div className="h-8 w-8 animate-spin rounded-full border-4 border-primary border-t-transparent" />
          </div>
        ) : isError ? (
          <div className="py-12 text-center text-destructive">
            Failed to load artifacts. Please try again.
          </div>
        ) : artifacts && artifacts.length > 0 ? (
          <motion.div 
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            className="grid sm:grid-cols-2 gap-6"
          >
            {artifacts.map((artifact) => (
              <Card key={artifact.relative_path} className="border-border shadow-sm hover:border-primary/40 transition-all rounded-xl overflow-hidden">
                <CardContent className="p-6 flex flex-col items-center text-center space-y-4">
                  <div className="p-4 bg-secondary/30 rounded-full">
                    {getIconForType(artifact.artifact_type)}
                  </div>
                  
                  <div>
                    <h4 className="font-bold text-lg text-foreground truncate" title={artifact.name}>
                      {artifact.name}
                    </h4>
                    <p className="text-sm text-muted-foreground mt-1">
                      <span className="capitalize">{artifact.artifact_type}</span> • {(artifact.size_bytes / 1024).toFixed(1)} KB
                    </p>
                  </div>

                  <Button 
                    variant="outline" 
                    className="w-full mt-2"
                    onClick={() => handleDownload(artifact.relative_path, artifact.name)}
                    disabled={downloadArtifactMutation.isPending}
                  >
                    <Download className="w-4 h-4 mr-2" />
                    Download
                  </Button>
                </CardContent>
              </Card>
            ))}
          </motion.div>
        ) : (
          <div className="py-16 text-center text-muted-foreground flex flex-col items-center">
            <Package className="w-12 h-12 mb-4 opacity-50" />
            <p className="text-lg font-medium text-foreground">No artifacts generated yet.</p>
            <p className="mt-1">Complete the Build stage to generate model artifacts.</p>
            <Button 
              variant="primary" 
              className="mt-6"
              onClick={() => navigate("/workspace/build")}
            >
              Go to Build Stage
            </Button>
          </div>
        )}
      </div>

      <div className="flex justify-center pt-10 border-t border-border mt-12">
        <Button
          size="lg"
          variant="primary"
          className="px-10 py-6 rounded-full text-lg shadow-sm hover:shadow-md transition-all group"
          onClick={handleFinish}
        >
          <Home className="w-5 h-5 mr-3" />
          Finish Project
        </Button>
      </div>
    </div>
  );
};

export default Artifacts;
