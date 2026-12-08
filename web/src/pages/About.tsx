import * as React from "react";
import { ArrowRight, FolderDot } from "lucide-react";
import { Button } from "../components/Button";
import { useNavigate } from "react-router-dom";

export const About: React.FC = () => {
  const navigate = useNavigate();
  return (
    <div className="flex flex-col min-h-full bg-background select-none pb-24">
      <section className="relative flex flex-col items-center justify-center px-6 text-center max-w-3xl mx-auto space-y-8 pt-32">
        <div className="flex items-center justify-center mb-4">
          <FolderDot className="h-16 w-16 text-primary" />
        </div>
        <div className="space-y-6">
          <h1 className="text-4xl md:text-5xl font-bold tracking-tight text-foreground font-sans">
            About PrismPath
          </h1>
          <p className="text-2xl text-foreground font-medium max-w-2xl mx-auto leading-relaxed border-l-4 border-primary pl-6 text-left">
            "PrismPath is a machine learning copilot that helps users understand their data, recommends suitable approaches, and guides them through building and evaluating models while keeping the final decisions in the user's hands."
          </p>
        </div>
      </section>

      <div className="max-w-3xl mx-auto px-6 w-full space-y-12 mt-24 text-lg text-muted-foreground leading-relaxed">
        <p>
          We built PrismPath because we believe machine learning should be accessible, transparent, and guided. Too many platforms behave like black boxes that take your data and output a model without explaining how or why.
        </p>
        <p>
          PrismPath flips that paradigm. Our core philosophy is simple:
        </p>
        <div className="bg-card border border-border rounded-xl p-8 text-center shadow-sm space-y-4">
          <h2 className="text-3xl font-bold text-primary">PrismPath recommends.</h2>
          <h2 className="text-3xl font-bold text-foreground">You decide.</h2>
        </div>
        <p>
          At every step of the machine learning lifecycle—from handling missing data to selecting the final deployment artifact—PrismPath analyzes the context, provides intelligent recommendations, and waits for your approval. You are always in the driver's seat.
        </p>
      </div>

      <section className="mt-32 py-24 px-6 border-t border-border bg-card/30 text-center">
        <div className="max-w-2xl mx-auto space-y-8">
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
export default About;
