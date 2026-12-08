import * as React from "react";
import { useNavigate, useLocation } from "react-router-dom";
import { motion } from "framer-motion";
import { Database, Search, Cpu, BarChart2, Package, ArrowRight, ArrowDown } from "lucide-react";
import { Button } from "../components/Button";

export const Home: React.FC = () => {
  const navigate = useNavigate();
  const location = useLocation();

  React.useEffect(() => {
    if (location.hash === "#how-it-works" || location.hash === "#stage-1") {
      setTimeout(() => {
        document.getElementById("stage-1")?.scrollIntoView({ behavior: "smooth" });
      }, 100);
    }
  }, [location]);

  const scrollToSection = (id: string) => {
    document.getElementById(id)?.scrollIntoView({ behavior: "smooth" });
  };

  return (
    <div className="flex flex-col min-h-full bg-background select-none pb-24">
      {/* Hero Section */}
      <section className="relative min-h-[80vh] flex flex-col items-center justify-center px-6 text-center max-w-5xl mx-auto space-y-8">
        <motion.div
          initial={{ opacity: 0, y: 15 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5 }}
          className="space-y-4"
        >
          <h1 className="text-5xl md:text-7xl font-bold tracking-tight text-foreground font-sans">
            ML-OS
          </h1>
          <p className="text-2xl md:text-3xl text-primary font-bold">
            Your Machine Learning Copilot
          </p>
        </motion.div>

        <motion.p
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ duration: 0.5, delay: 0.2 }}
          className="text-lg md:text-xl text-muted-foreground/90 max-w-2xl mx-auto leading-relaxed"
        >
          Turn your dataset into a production-ready machine learning model — with ML-OS guiding every decision.
        </motion.p>



        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5, delay: 0.5 }}
          className="flex flex-col items-center gap-6 pt-4"
        >
          <Button
            variant="primary"
            size="lg"
            className="px-10 py-6 text-lg rounded-full shadow-lg hover:shadow-xl transition-all group"
            onClick={() => navigate("/login")}
          >
            Get Started
            <ArrowRight className="h-5 w-5 ml-2 group-hover:translate-x-1 transition-transform" />
          </Button>
          <button 
            onClick={() => scrollToSection('stage-1')}
            className="text-sm font-medium text-muted-foreground hover:text-foreground flex flex-col items-center gap-2 group"
          >
            See how it works
            <ArrowDown className="w-4 h-4 group-hover:translate-y-1 transition-transform" />
          </button>
        </motion.div>
      </section>

      {/* Story Sections */}
      <div className="max-w-4xl mx-auto px-6 w-full space-y-32">
        
        {/* Stage 1 */}
        <section id="stage-1" className="scroll-mt-32 space-y-8">
          <div className="space-y-4 text-center md:text-left">
            <div className="flex items-center justify-center md:justify-start gap-4 text-primary mb-2">
              <Database className="w-8 h-8" />
              <span className="font-mono font-bold tracking-widest uppercase">01 — Dataset</span>
            </div>
            <h2 className="text-3xl md:text-4xl font-bold">Start with your problem and your data.</h2>
          </div>
          
          <div className="grid md:grid-cols-2 gap-8 items-start">
            <div className="space-y-4 text-muted-foreground text-lg leading-relaxed">
              <p>You describe the problem you want to solve, provide the dataset, and identify your target variable.</p>
              <p>ML-OS immediately understands the dataset structure.</p>
            </div>
            <div className="bg-card border border-border rounded-xl p-8 space-y-6 shadow-sm">
              <div>
                <h4 className="text-sm font-bold text-foreground mb-2 flex items-center gap-2">
                  <div className="w-2 h-2 rounded-full bg-primary" />
                  What ML-OS does
                </h4>
                <ul className="text-sm text-muted-foreground space-y-2 pl-4 border-l-2 border-primary/20">
                  <li>Inspects dataset structure and types</li>
                  <li>Identifies rows, columns, and memory footprint</li>
                  <li>Detects obvious data issues instantly</li>
                </ul>
              </div>
              <div>
                <h4 className="text-sm font-bold text-foreground mb-2 flex items-center gap-2">
                  <div className="w-2 h-2 rounded-full bg-foreground" />
                  What YOU decide
                </h4>
                <ul className="text-sm text-muted-foreground space-y-2 pl-4 border-l-2 border-border">
                  <li>What problem you want to solve</li>
                  <li>Which dataset is appropriate</li>
                  <li>The target variable to predict</li>
                </ul>
              </div>
            </div>
          </div>
        </section>

        {/* Stage 2 */}
        <section className="scroll-mt-32 space-y-8">
          <div className="space-y-4 text-center md:text-left">
            <div className="flex items-center justify-center md:justify-start gap-4 text-primary mb-2">
              <Search className="w-8 h-8" />
              <span className="font-mono font-bold tracking-widest uppercase">02 — Analyze</span>
            </div>
            <h2 className="text-3xl md:text-4xl font-bold">Understand what your data is telling you.</h2>
          </div>
          
          <div className="grid md:grid-cols-2 gap-8 items-start">
            <div className="order-2 md:order-1 bg-card border border-border rounded-xl p-8 space-y-6 shadow-sm">
              <h4 className="text-sm font-bold text-foreground mb-4">ML-OS Recommends</h4>
              <div className="space-y-4 bg-secondary/30 p-4 rounded-lg border border-border/50">
                <div className="space-y-1">
                  <span className="text-xs font-bold text-warning">RISK DETECTED</span>
                  <p className="text-sm text-foreground">Target variable is highly imbalanced (90/10 split).</p>
                </div>
                <div className="space-y-1">
                  <span className="text-xs font-bold text-primary">RECOMMENDATION</span>
                  <p className="text-sm text-muted-foreground">Apply SMOTE during preprocessing to balance the classes and prevent model bias.</p>
                </div>
              </div>
              <p className="text-xs font-bold text-center text-muted-foreground uppercase tracking-widest pt-2">The user remains in control</p>
            </div>
            <div className="order-1 md:order-2 space-y-4 text-muted-foreground text-lg leading-relaxed">
              <p>ML-OS performs an automated exploratory data analysis. It profiles the dataset for missing values, target distribution, class imbalance, and feature characteristics.</p>
              <p>It highlights potential risks and explicitly recommends preprocessing steps. But you review the findings and decide if you agree.</p>
            </div>
          </div>
        </section>

        {/* Stage 3 */}
        <section className="scroll-mt-32 space-y-8">
          <div className="space-y-4 text-center md:text-left">
            <div className="flex items-center justify-center md:justify-start gap-4 text-primary mb-2">
              <Cpu className="w-8 h-8" />
              <span className="font-mono font-bold tracking-widest uppercase">03 — Build</span>
            </div>
            <h2 className="text-3xl md:text-4xl font-bold">Choose what you want to train.</h2>
          </div>
          
          <div className="grid md:grid-cols-2 gap-8 items-start">
            <div className="space-y-4 text-muted-foreground text-lg leading-relaxed">
              <p>ML-OS does NOT blindly train everything. Instead, it acts as your guide.</p>
              <p>It recommends suitable candidate models based on the dataset's unique characteristics and explains why each model is a good fit.</p>
              <p className="font-bold text-foreground">You select which models to train.</p>
            </div>
            <div className="bg-card border border-border rounded-xl p-8 space-y-6 shadow-sm">
              <h4 className="text-sm font-bold text-foreground">ML-OS Recommends</h4>
              <div className="space-y-4">
                <div className="border border-primary/30 rounded-lg p-4 bg-primary/5">
                  <div className="flex items-center justify-between mb-2">
                    <span className="font-bold text-foreground">Random Forest</span>
                    <span className="text-primary text-sm tracking-widest">★★★★★</span>
                  </div>
                  <p className="text-xs text-muted-foreground">Good fit for mixed tabular data and robust against non-linear relationships.</p>
                </div>
                <div className="border border-border rounded-lg p-4 bg-secondary/10">
                  <div className="flex items-center justify-between mb-2">
                    <span className="font-bold text-foreground">XGBoost</span>
                    <span className="text-primary text-sm tracking-widest">★★★★☆</span>
                  </div>
                  <p className="text-xs text-muted-foreground">Strong candidate for structured classification problems.</p>
                </div>
              </div>
              <div className="pt-4 border-t border-border flex justify-center">
                <Button variant="secondary" className="w-full font-bold">YOU DECIDE</Button>
              </div>
            </div>
          </div>
        </section>

        {/* Stage 4 */}
        <section className="scroll-mt-32 space-y-8">
          <div className="space-y-4 text-center md:text-left">
            <div className="flex items-center justify-center md:justify-start gap-4 text-primary mb-2">
              <BarChart2 className="w-8 h-8" />
              <span className="font-mono font-bold tracking-widest uppercase">04 — Evaluate</span>
            </div>
            <h2 className="text-3xl md:text-4xl font-bold">Compare models before making the final decision.</h2>
          </div>
          
          <div className="grid md:grid-cols-2 gap-8 items-start">
            <div className="order-2 md:order-1 bg-card border border-border rounded-xl p-8 space-y-6 shadow-sm">
              <div className="overflow-hidden rounded-lg border border-border text-sm">
                <div className="grid grid-cols-4 bg-secondary/50 font-bold p-3 text-xs text-muted-foreground uppercase">
                  <div className="col-span-2">Model</div>
                  <div>Score</div>
                  <div className="text-center">ML-OS</div>
                </div>
                <div className="grid grid-cols-4 items-center p-3 border-t border-border bg-primary/5">
                  <div className="col-span-2 font-bold text-foreground">Random Forest</div>
                  <div className="font-mono">0.94</div>
                  <div className="text-center text-xs font-bold text-primary">BEST</div>
                </div>
                <div className="grid grid-cols-4 items-center p-3 border-t border-border">
                  <div className="col-span-2 font-medium text-muted-foreground">XGBoost</div>
                  <div className="font-mono text-muted-foreground">0.91</div>
                  <div className="text-center text-xs text-muted-foreground">-</div>
                </div>
              </div>
              <p className="text-sm font-medium text-center text-foreground mt-4">"The final decision is yours."</p>
            </div>
            <div className="order-1 md:order-2 space-y-4 text-muted-foreground text-lg leading-relaxed">
              <p>Metrics don't mean much without context.</p>
              <p>ML-OS analyzes the actual training results, comparing performance and stability across your selected candidates.</p>
              <p>It recommends the strongest candidate, but the final choice of which model to deploy remains completely yours.</p>
            </div>
          </div>
        </section>

        {/* Stage 5 */}
        <section className="scroll-mt-32 space-y-8">
          <div className="space-y-4 text-center md:text-left">
            <div className="flex items-center justify-center md:justify-start gap-4 text-primary mb-2">
              <Package className="w-8 h-8" />
              <span className="font-mono font-bold tracking-widest uppercase">05 — Artifacts</span>
            </div>
            <h2 className="text-3xl md:text-4xl font-bold">Leave with something you can actually use.</h2>
          </div>
          
          <div className="grid md:grid-cols-2 gap-8 items-start">
            <div className="space-y-4 text-muted-foreground text-lg leading-relaxed">
              <p>A machine learning model is only valuable if it can be deployed.</p>
              <p>Once you've made your final decision, ML-OS automatically packages your trained model, the necessary preprocessing pipeline, and configuration files into standardized artifacts.</p>
              <p>Ready to be downloaded and integrated into your application.</p>
            </div>
            <div className="bg-card border border-border rounded-xl p-8 shadow-sm">
              <div className="flex flex-col gap-4">
                <div className="flex items-center gap-3 p-3 bg-secondary/20 border border-border rounded-lg">
                  <div className="w-8 h-8 rounded bg-primary/10 flex items-center justify-center text-primary font-mono text-xs font-bold">.pkl</div>
                  <span className="text-sm font-medium">Trained Model Pipeline</span>
                </div>
                <div className="flex items-center gap-3 p-3 bg-secondary/20 border border-border rounded-lg">
                  <div className="w-8 h-8 rounded bg-primary/10 flex items-center justify-center text-primary font-mono text-xs font-bold">.json</div>
                  <span className="text-sm font-medium">Model Configuration</span>
                </div>
                <div className="flex items-center gap-3 p-3 bg-secondary/20 border border-border rounded-lg">
                  <div className="w-8 h-8 rounded bg-primary/10 flex items-center justify-center text-primary font-mono text-xs font-bold">.txt</div>
                  <span className="text-sm font-medium">Evaluation Metrics</span>
                </div>
              </div>
            </div>
          </div>
        </section>

      </div>

      {/* Final CTA */}
      <section className="mt-32 py-24 px-6 border-t border-border bg-card/30 text-center">
        <div className="max-w-2xl mx-auto space-y-8">
          <h2 className="text-4xl font-bold text-foreground">Ready to build with ML-OS?</h2>
          <p className="text-xl text-muted-foreground">
            Start with your problem. Let ML-OS guide the machine learning process.
          </p>
          <div className="flex flex-col items-center gap-4 pt-4">
            <Button
              variant="primary"
              size="lg"
              className="px-12 py-6 text-lg rounded-full shadow-lg"
              onClick={() => navigate("/login")}
            >
              Get Started
              <ArrowRight className="h-5 w-5 ml-2" />
            </Button>
            <p className="text-sm text-muted-foreground">
              Already have an account?{" "}
              <button onClick={() => navigate("/login")} className="text-primary hover:underline font-medium">
                Sign in
              </button>
            </p>
          </div>
        </div>
      </section>

    </div>
  );
};
export default Home;
