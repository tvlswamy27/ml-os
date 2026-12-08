import {
  Brain, Compass, Database, FlaskConical, Lightbulb, Scissors, Target, Trophy, Wand2,
  type LucideIcon,
} from "lucide-react";

export interface Theme {
  label: string;
  icon: LucideIcon;
  color: string; // main colour, readable as text on white
  bright: string; // second colour for gradients
  soft: string; // page tint
}

/** One colour per stage, so learners always know where they are. */
export const THEMES: Record<string, Theme> = {
  problem: { label: "Problem", icon: Compass, color: "#6d28d9", bright: "#a78bfa", soft: "#f5f3ff" },
  task: { label: "Success", icon: Target, color: "#be185d", bright: "#f472b6", soft: "#fdf2f8" },
  data: { label: "Data", icon: Database, color: "#1d4ed8", bright: "#60a5fa", soft: "#eff6ff" },
  split: { label: "Test split", icon: Scissors, color: "#0e7490", bright: "#22d3ee", soft: "#ecfeff" },
  prepare: { label: "Prepare", icon: FlaskConical, color: "#0f766e", bright: "#2dd4bf", soft: "#f0fdfa" },
  features: { label: "Features", icon: Wand2, color: "#4d7c0f", bright: "#a3e635", soft: "#f7fee7" },
  model: { label: "Models", icon: Brain, color: "#b45309", bright: "#fbbf24", soft: "#fffbeb" },
  evaluate: { label: "Evaluate", icon: Trophy, color: "#c2410c", bright: "#fb923c", soft: "#fff7ed" },
  recommend: { label: "Recommend", icon: Lightbulb, color: "#b91c1c", bright: "#fb7185", soft: "#fff1f2" },
};

export const themeStyle = (t: Theme) =>
  ({ "--c": t.color, "--b": t.bright, "--s": t.soft }) as React.CSSProperties;

/* Shared entrance animation: children appear one after another. */
export const list = { hidden: {}, show: { transition: { staggerChildren: 0.055 } } };
export const item = { hidden: { opacity: 0, y: 14 }, show: { opacity: 1, y: 0 } };
