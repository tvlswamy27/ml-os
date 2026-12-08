import * as React from "react";
import { ArrowRight } from "lucide-react";
import { Button } from "../components/Button";
import { useNavigate } from "react-router-dom";

export const Features: React.FC = () => {
  const navigate = useNavigate();
  return (
    <div className="flex flex-col min-h-full bg-background select-none pb-24">
      <section className="relative flex flex-col items-center justify-center px-6 text-center max-w-4xl mx-auto space-y-8 pt-32">
        <div className="space-y-4">
          <h1 className="text-4xl md:text-5xl font-bold tracking-tight text-foreground font-sans">
            Product Capabilities
          </h1>
          <p className="text-xl text-muted-foreground/90 max-w-2xl mx-auto leading-relaxed">
            Everything you need to turn your data into a production-ready model, with full transparency and control.
          </p>
        </div>
      </section>

      <div className="max-w-4xl mx-auto px-6 w-full space-y-16 mt-24">
        <div className="grid md:grid-cols-2 gap-8 items-start">
          <div className="bg-card border border-border rounded-xl p-8 space-y-4 shadow-sm">
            <h3 className="text-xl font-bold text-foreground">Dataset Understanding</h3>
            <p className="text-muted-foreground leading-relaxed">
              PrismPath instantly inspects your dataset structure, identifying memory footprint, feature distributions, and potential data issues before they become problems.
            </p>
          </div>
          <div className="bg-card border border-border rounded-xl p-8 space-y-4 shadow-sm">
            <h3 className="text-xl font-bold text-foreground">Intelligent Recommendations</h3>
            <p className="text-muted-foreground leading-relaxed">
              From missing value imputation strategies to candidate model selection, PrismPath analyzes the data and provides explicit recommendations with justifications.
            </p>
          </div>
          <div className="bg-card border border-border rounded-xl p-8 space-y-4 shadow-sm">
            <h3 className="text-xl font-bold text-foreground">Model Building & Evaluation</h3>
            <p className="text-muted-foreground leading-relaxed">
              Train multiple models simultaneously. PrismPath tracks performance, compares candidates, and highlights the best performing model.
            </p>
          </div>
          <div className="bg-card border border-border rounded-xl p-8 space-y-4 shadow-sm">
            <h3 className="text-xl font-bold text-foreground">Artifact Generation</h3>
            <p className="text-muted-foreground leading-relaxed">
              Download your final selected model along with its preprocessing pipeline and deployment configurations, ready to be pushed to production.
            </p>
          </div>
        </div>
      </div>

      <section className="mt-32 py-24 px-6 border-t border-border bg-card/30 text-center">
        <div className="max-w-2xl mx-auto space-y-8">
          <h2 className="text-4xl font-bold text-foreground">Ready to get started?</h2>
          <Button
            variant="primary"
            size="lg"
            className="px-12 py-6 text-lg rounded-full shadow-lg"
            onClick={() => navigate("/login")}
          >
            Get Started
            <ArrowRight className="h-5 w-5 ml-2" />
          </Button>
        </div>
      </section>
    </div>
  );
};
export default Features;
