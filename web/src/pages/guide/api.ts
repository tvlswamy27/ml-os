import { apiClient } from "../../services/apiClient";

export interface Option { value: string; label: string; hint?: string }
export interface Slide { title: string; text: string; example: string; terms: [string, string][]; simple?: string }
export interface Story { title: string; what: string; lesson: string; source: string }
export interface CurvePoint { t: number; tp: number; fp: number; fn: number; tn: number }
export type Demo =
  | { kind: "folds"; rows: number }
  | { kind: "threshold"; points: CurvePoint[]; positives: number; total: number };
export interface Guess { question: string; answer: number; unit: string; reveal: string }
export interface Decision {
  key: string;
  prompt: string;
  why: string;
  options: Option[];
  recommended: string | string[];
  multiple: boolean;
}
export interface Quiz { question: string; options: string[]; answer: number; explanation: string; traps?: string[]; again?: Quiz }
export interface ScatterPlot { kind: "scatter"; groups: string[]; points: [number, number, number][] }
export interface LinesPlot {
  kind: "lines";
  x: string[];
  note: string;
  marker: number | null;
  series: { name: string; values: (number | null)[]; style: "solid" | "dashed" | "dotted" }[];
}
export type Plot = ScatterPlot | LinesPlot;
export type Goal = "predict" | "forecast" | "cluster" | "anomaly" | "reduce";
export interface Done {
  title: string;
  findings: string[];
  decisions: { prompt: string; why: string; chosen: string | string[]; recommended: string | string[]; label?: string | string[] }[];
  outcome: { done: string[]; quiz: Quiz[]; interview: [string, string][] };
}
export interface ProjectView {
  id: string;
  name: string;
  goal: Goal;
  stages: { key: string; done: boolean }[];
  current: string | null;
  step: { key: string; title: string; goal: string; findings: string[]; decisions: Decision[]; learn: string; lesson: Slide[]; guess: Guess | null; demo: Demo | null; story: Story | null } | null;
  history: Record<string, Done>;
  quiz: Record<string, boolean[]>;
  scores: { name: string; score: number; chosen: boolean }[];
  metric: string | null;
  metrics: Record<string, number>;
  importance: [string, number][];
  importance_label: string;
  plots: Record<string, Plot>;
}
export interface ProjectSummary { id: string; name: string; done: number; total: number }

const base = "/api/guided";

export const guideApi = {
  list: () => apiClient.get<ProjectSummary[]>(`${base}/projects`),
  get: (id: string) => apiClient.get<ProjectView>(`${base}/projects/${id}`),
  // Without a file, the project uses the built-in sample data.
  create: (file: File | null, title: string, problem: string) => {
    const form = new FormData();
    form.append("title", title);
    form.append("problem", problem);
    if (file) form.append("file", file);
    return apiClient.upload<ProjectView>(`${base}/${file ? "projects" : "sample"}`, form);
  },
  submit: (id: string, stage: string, choices: Record<string, string | string[]>) =>
    apiClient.post<ProjectView>(`${base}/projects/${id}/submit`, { stage, choices }),
  quiz: (id: string, stage: string, results: boolean[]) =>
    apiClient.post(`${base}/projects/${id}/quiz`, { stage, results }),
  back: (id: string, stage: string) => apiClient.post<ProjectView>(`${base}/projects/${id}/back`, { stage }),
  remove: (id: string) => apiClient.delete(`${base}/projects/${id}`),
  download: (id: string, name: string) => apiClient.download(`${base}/projects/${id}/download/${name}`, name),
  predict: (id: string, file: File) => {
    const form = new FormData();
    form.append("file", file);
    return apiClient.download(`${base}/projects/${id}/predict`, "predictions.csv", form);
  },
};
