import * as React from "react";
import { useNavigate } from "react-router-dom";
import { AnimatePresence, MotionConfig, motion } from "framer-motion";
import { ArrowLeft, ArrowRight, Check, Download, LayoutGrid, LogOut, RotateCcw, Sparkles, Trash2, Upload } from "lucide-react";
import { guideApi, type Goal, type ProjectSummary, type ProjectView } from "./api";
import { DecisionCard, Findings, GuessCard, Lesson, QuizCard, Visual } from "./parts";
import { DemoCard, MockInterview, StoryCard } from "./teach";
import { THEMES, item, list, themeStyle } from "./theme";
import { useAuth } from "../../hooks/useAuth";
import "./guide.css";

const KEYS = Object.keys(THEMES);

const Loader: React.FC<{ text: string }> = ({ text }) => (
  <motion.div className="gd-loader" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} role="status">
    <div>
      {[0, 1, 2, 3].map((i) => (
        <motion.i key={i} animate={{ y: [0, -18, 0] }} transition={{ repeat: Infinity, duration: 0.8, delay: i * 0.12 }} />
      ))}
    </div>
    <p>{text}</p>
  </motion.div>
);

// Asked after the data is chosen and before stage 1. A null file means the sample data.
const Details: React.FC<{
  file: File | null;
  onStart: (title: string, problem: string) => void;
  onCancel: () => void;
}> = ({ file, onStart, onCancel }) => {
  const [title, setTitle] = React.useState(file ? "" : "Customer churn");
  const [problem, setProblem] = React.useState(
    file ? "" : "Find which customers are likely to leave, so the team can contact them in time.");
  const ready = title.trim() !== "" && problem.trim() !== "";
  return (
    <form className="gd-card gd-details" onSubmit={(e) => { e.preventDefault(); if (ready) onStart(title, problem); }}>
      <h2>Tell me about your project</h2>
      <p>Data: <b>{file ? file.name : "sample customer data"}</b></p>
      <label>
        Project title
        <input value={title} onChange={(e) => setTitle(e.target.value)} maxLength={80} required autoFocus
          placeholder="e.g. Customer churn" />
      </label>
      <label>
        What problem do you want to solve?
        <textarea value={problem} onChange={(e) => setProblem(e.target.value)} maxLength={500} required rows={4}
          placeholder="e.g. Find which customers are likely to leave, so the team can contact them in time." />
      </label>
      <div className="gd-actions">
        <button type="button" className="gd-secondary" onClick={onCancel}>Back</button>
        <button type="submit" className="gd-primary" disabled={!ready}>Start the stages <ArrowRight size={18} /></button>
      </div>
    </form>
  );
};

const GOAL_CHIPS = [
  ["Predict", "a category or a number"],
  ["Forecast", "a number over time"],
  ["Find groups", "such as customer types"],
  ["Spot unusual rows", "fraud, faults, errors"],
  ["Simplify", "many columns into a few"],
];

const Home: React.FC<{
  projects: ProjectSummary[];
  onOpen: (id: string) => void;
  onSample: () => void;
  onUpload: (file: File) => void;
  onDelete: (project: ProjectSummary) => void;
}> = ({ projects, onOpen, onSample, onUpload, onDelete }) => (
  <motion.div className="gd-home" variants={list} initial="hidden" animate="show">
    <motion.h1 variants={item}>Solve a real data science problem.<br /><span>Understand every step.</span></motion.h1>
    <motion.p variants={item}>Guided stages from question to report. You make the decisions, PrismPath explains them, and you finish ready to talk about your project.</motion.p>
    <motion.ul className="gd-goals" variants={list}>
      {GOAL_CHIPS.map(([label, text]) => (
        <motion.li key={label} variants={item}><b>{label}</b> {text}</motion.li>
      ))}
    </motion.ul>
    <motion.div className="gd-journey" variants={list}>
      {KEYS.map((key) => {
        const t = THEMES[key];
        return (
          <motion.div key={key} variants={item} style={themeStyle(t)} whileHover={{ y: -8, rotate: -3 }}>
            <t.icon size={22} />
            <span>{t.label}</span>
          </motion.div>
        );
      })}
    </motion.div>
    <motion.div className="gd-start" variants={item}>
      <label className="gd-primary">
        <Upload size={18} /> Upload your CSV
        <input type="file" accept=".csv" onChange={(e) => { const f = e.target.files?.[0]; if (f) onUpload(f); e.target.value = ""; }} />
      </label>
      <button type="button" className="gd-secondary" onClick={onSample}><Sparkles size={18} /> Try sample data</button>
    </motion.div>
    {projects.length > 0 && (
      <motion.div className="gd-projects" variants={item}>
        <h2>Continue a project</h2>
        {projects.map((p) => (
          <motion.div key={p.id} className="gd-project" whileHover={{ x: 6 }}>
            <button type="button" onClick={() => onOpen(p.id)}>
              <strong>{p.name}</strong>
              <span className="gd-progress"><i style={{ width: `${(p.done / p.total) * 100}%` }} /></span>
              <small>{p.done} of {p.total} stages</small>
            </button>
            <button type="button" aria-label={`Delete ${p.name}`} onClick={() => onDelete(p)}><Trash2 size={16} /></button>
          </motion.div>
        ))}
      </motion.div>
    )}
  </motion.div>
);

const Flashcard: React.FC<{ question: string; answer: string }> = ({ question, answer }) => {
  const [open, setOpen] = React.useState(false);
  return (
    <motion.button type="button" layout className={`gd-flash ${open ? "open" : ""}`} onClick={() => setOpen(!open)}
      variants={item} whileHover={{ y: -4 }} aria-expanded={open}>
      <strong>{question}</strong>
      {open
        ? <motion.span initial={{ opacity: 0, rotateX: -60 }} animate={{ opacity: 1, rotateX: 0 }}>{answer}</motion.span>
        : <small>Say your answer out loud, then click to compare</small>}
    </motion.button>
  );
};

const downloads = (goal: Goal) => [
  ["report.docx", "Project report (Word)"],
  ["interview_notes.docx", "Interview notes (Word)"],
  ...({
    forecast: [["results.csv", "Forecast (CSV)"]],
    cluster: [["results.csv", "Rows with their group (CSV)"]],
    anomaly: [["results.csv", "Rows with anomaly scores (CSV)"]],
    reduce: [["results.csv", "Rows as components (CSV)"]],
    predict: [],
  } as Record<Goal, string[][]>)[goal],
  ["train.py", "train.py"],
  [goal === "forecast" ? "timeseries_steps.py" : "pipeline_steps.py", goal === "forecast" ? "timeseries_steps.py" : "pipeline_steps.py"],
  ["config.json", "config.json"],
  ["model.joblib", "model.joblib"],
];

const REUSE: Record<Goal, { title: string; text: string; button: string; done: string }> = {
  predict: {
    title: "Use your model on new data",
    text: "Upload a CSV with the same input columns. You do not need the column you predicted.",
    button: "Score a CSV",
    done: "predictions.csv holds your rows with the model's answers added.",
  },
  forecast: {
    title: "Forecast from newer data",
    text: "Upload a CSV with the same date and value columns, ending later than your original data. The same model is refitted on it and forecasts the next periods.",
    button: "Forecast from a CSV",
    done: "predictions.csv holds the forecast for the periods after the last date in your file.",
  },
  cluster: {
    title: "Place new rows in your groups",
    text: "Upload a CSV with the same input columns. Each row is given the number of the group it fits best.",
    button: "Assign groups to a CSV",
    done: "predictions.csv holds your rows with a group number added.",
  },
  anomaly: {
    title: "Check new rows",
    text: "Upload a CSV with the same input columns. Each row gets an anomaly score and a flag, judged against what was normal in your original data.",
    button: "Check a CSV",
    done: "predictions.csv holds your rows with an anomaly score and flag added.",
  },
  reduce: {
    title: "Convert new rows",
    text: "Upload a CSV with the same input columns. Each row is rewritten as the components you chose.",
    button: "Convert a CSV",
    done: "predictions.csv holds your rows with their component values added.",
  },
};

const Finished: React.FC<{ view: ProjectView; onError: (e: unknown) => void }> = ({ view, onError }) => {
  const answers = Object.values(view.quiz).flat();
  const cards = KEYS.flatMap((key) => view.history[key]?.outcome.interview ?? []);
  const [scored, setScored] = React.useState<string | null>(null);
  const [mock, setMock] = React.useState(false);
  const predict = (file: File) => {
    setScored("Working on your file…");
    guideApi.predict(view.id, file)
      .then(() => setScored(`Done, from ${file.name}: ${REUSE[view.goal].done}`))
      .catch((e) => { setScored(null); onError(e); });
  };
  return (
    <motion.div variants={list} initial="hidden" animate="show" className="gd-stack">
      <motion.section className="gd-card gd-trophy" variants={item}>
        <motion.div animate={{ y: [0, -10, 0], rotate: [0, -6, 6, 0] }} transition={{ repeat: Infinity, duration: 3 }}>🏆</motion.div>
        <h2>Project complete!</h2>
        <p>{answers.length ? `You answered ${answers.filter(Boolean).length} of ${answers.length} questions correctly.` : "Practise with the interview cards below."}</p>
        <div className="gd-downloads">
          {downloads(view.goal).map(([name, label]) => (
            <button type="button" key={name} className="gd-secondary" onClick={() => guideApi.download(view.id, name).catch(onError)}>
              <Download size={15} /> {label}
            </button>
          ))}
        </div>
      </motion.section>
      <motion.section className="gd-card gd-trophy" variants={item}>
        <h3>{REUSE[view.goal].title}</h3>
        <p>{REUSE[view.goal].text}</p>
        <div className="gd-start">
          <label className="gd-primary">
            <Upload size={18} /> {REUSE[view.goal].button}
            <input type="file" accept=".csv" onChange={(e) => { const f = e.target.files?.[0]; if (f) predict(f); e.target.value = ""; }} />
          </label>
        </div>
        {scored && <p className="gd-hint" role="status">{scored}</p>}
      </motion.section>
      {mock
        ? <MockInterview cards={cards} onClose={() => setMock(false)} />
        : (
          <motion.section className="gd-card gd-trophy" variants={item}>
            <h3>Mock interview</h3>
            <p>Answer {cards.length} questions from your own project in your own words, then compare with the model answers.</p>
            <div className="gd-start">
              <button type="button" className="gd-primary" onClick={() => setMock(true)}>Start the mock interview</button>
            </div>
          </motion.section>
        )}
      <motion.h2 variants={item}>Interview flashcards</motion.h2>
      <motion.div className="gd-flashes" variants={list}>
        {cards.map(([q, a]) => <Flashcard key={q} question={q} answer={a} />)}
      </motion.div>
    </motion.div>
  );
};

export const GuidePage: React.FC = () => {
  const [projects, setProjects] = React.useState<ProjectSummary[]>([]);
  const [view, setView] = React.useState<ProjectView | null>(null);
  // The stage on screen. A finished stage shows its result; the current one shows its decisions.
  const [shown, setShown] = React.useState<string | null>(null);
  const [choices, setChoices] = React.useState<Record<string, string | string[]>>({});
  const [busy, setBusy] = React.useState<string | null>(null);
  const [error, setError] = React.useState<string | null>(null);
  const [results, setResults] = React.useState<boolean[]>([]); // quiz answers given on this screen
  const [draft, setDraft] = React.useState<{ file: File | null } | null>(null); // data chosen, details not yet given
  const navigate = useNavigate();
  const { logoutMutation } = useAuth();

  const fail = React.useCallback((e: unknown) => setError(e instanceof Error ? e.message : "Something went wrong."), []);
  const refresh = React.useCallback(() => { guideApi.list().then(setProjects).catch(fail); }, [fail]);
  React.useEffect(refresh, [refresh]);

  const display = (next: ProjectView, stage: string | null) => {
    setView(next);
    setShown(stage);
    setChoices({});
    setResults([]);
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  const run = async (message: string, action: () => Promise<void>) => {
    setBusy(message);
    setError(null);
    try { await action(); } catch (e) { fail(e); } finally { setBusy(null); }
  };

  const open = (load: () => Promise<ProjectView>, message: string) =>
    run(message, async () => { const next = await load(); display(next, next.current); });

  const home = () => { setDraft(null); setView(null); setShown(null); setError(null); refresh(); };

  const stageKey = shown ?? "finish";
  const theme = THEMES[shown ?? view?.current ?? "recommend"] ?? THEMES.problem;
  const done = view && shown ? view.history[shown] : undefined;
  const step = view && shown && shown === view.current ? view.step : null;
  const next = view?.current ?? null;

  // Back and Next arrows. The position after the last stage is the results screen.
  const position = view ? (shown ? view.stages.findIndex((s) => s.key === shown) : view.stages.length) : -1;
  const goBack = () => { if (view) display(view, view.stages[position - 1].key); };
  const goForward = () => { if (view) display(view, view.stages[position + 1]?.key ?? null); };
  const previousKey = view?.stages[position - 1]?.key;
  const forwardKey = view?.stages[position + 1]?.key;

  const submit = () => {
    if (!view || !step) return;
    const body = Object.fromEntries(step.decisions.map((d) => [d.key, choices[d.key] ?? d.recommended]));
    const slow = ["split", "prepare", "features", "model", "evaluate"].includes(step.key);
    run(slow ? "Training and comparing models. This can take a moment…" : "Working…", async () => {
      display(await guideApi.submit(view.id, step.key, body), step.key);
    });
  };

  const answer = (correct: boolean) => {
    if (!view || !shown) return;
    const all = [...results, correct];
    setResults(all);
    guideApi.quiz(view.id, shown, all).then(() =>
      setView((v) => v && { ...v, quiz: { ...v.quiz, [shown]: all } })).catch(fail);
  };

  const redo = () => {
    if (!view || !shown) return;
    if (!window.confirm("Redo this stage? Your decisions from here onwards will be cleared.")) return;
    run("Rewinding…", async () => display(await guideApi.back(view.id, shown), shown));
  };

  return (
    <MotionConfig reducedMotion="user">
      <div className="gd-root" style={themeStyle(view ? theme : THEMES.problem)}>
        <div className="gd-blobs" aria-hidden><i /><i /><i /></div>
        <header className="gd-header">
          <button type="button" className="gd-logo" onClick={home}><span>Prism</span>Path</button>
          {view && <em>{view.name}</em>}
          <button type="button" className="gd-logout"
            onClick={() => logoutMutation.mutate(undefined, { onSuccess: () => navigate("/login") })}>
            <LogOut size={16} /> Log out
          </button>
        </header>

        {view && (
          <nav className="gd-stepper" aria-label="Project stages">
            {view.stages.map((s, i) => {
              const t = THEMES[s.key];
              const reachable = s.done || s.key === view.current;
              return (
                <button type="button" key={s.key} style={themeStyle(t)} disabled={!reachable}
                  className={`${s.done ? "done" : ""} ${shown === s.key ? "active" : ""}`}
                  aria-current={shown === s.key ? "step" : undefined}
                  onClick={() => display(view, s.key)}>
                  <span>
                    {shown === s.key && <motion.i layoutId="halo" className="gd-halo" />}
                    {s.done && shown !== s.key ? <Check size={18} strokeWidth={3} /> : <t.icon size={18} />}
                  </span>
                  <small>{i + 1}. {t.label}</small>
                </button>
              );
            })}
          </nav>
        )}

        {view && (
          <div className="gd-arrows">
            <button type="button" className="gd-to-projects" onClick={home}><LayoutGrid size={17} /> My projects</button>
            {previousKey && (
              <button type="button" onClick={goBack}><ArrowLeft size={18} /> {THEMES[previousKey].label}</button>
            )}
            {done && (
              <button type="button" className="gd-forward" onClick={goForward}>
                {forwardKey ? THEMES[forwardKey].label : "Results"} <ArrowRight size={18} />
              </button>
            )}
          </div>
        )}

        {error && (
          <motion.div className="gd-error" role="alert" initial={{ y: -12, opacity: 0 }} animate={{ y: 0, opacity: 1 }}>
            {error} <button type="button" onClick={() => setError(null)}>Dismiss</button>
          </motion.div>
        )}

        <main>
          <AnimatePresence mode="wait">
            <motion.div key={view ? `${view.id}-${stageKey}-${done ? "done" : "step"}` : draft ? "details" : "home"}
              initial={{ opacity: 0, x: 50 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -50 }}
              transition={{ duration: 0.28 }}>
              {!view && draft && (
                <Details file={draft.file} onCancel={home}
                  onStart={(title, problem) => open(async () => {
                    const created = await guideApi.create(draft.file, title, problem);
                    setDraft(null);
                    return created;
                  }, "Reading your data…")} />
              )}

              {!view && !draft && (
                <Home projects={projects} onSample={() => setDraft({ file: null })}
                  onUpload={(file) => { setError(null); setDraft({ file }); }}
                  onOpen={(id) => open(() => guideApi.get(id), "Opening project…")}
                  onDelete={(p) => {
                    if (window.confirm(`Delete "${p.name}" permanently?`)) {
                      run("Deleting…", async () => { await guideApi.remove(p.id); refresh(); });
                    }
                  }} />
              )}

              {view && shown === null && <Finished view={view} onError={fail} />}

              {view && shown && (step || done) && (
                <div className="gd-stack">
                  <div className="gd-hero">
                    <motion.div animate={{ y: [0, -8, 0], rotate: [0, 5, 0] }} transition={{ repeat: Infinity, duration: 4 }}>
                      <theme.icon size={34} />
                    </motion.div>
                    <div>
                      <small>Stage {view.stages.findIndex((s) => s.key === shown) + 1} of {view.stages.length}</small>
                      <h2>{step?.title ?? done?.title}</h2>
                      {step && <p>{step.goal}</p>}
                    </div>
                  </div>

                  {step && (
                    <motion.div className="gd-stack" variants={list} initial="hidden" animate="show">
                      {step.lesson?.length > 0 && <Lesson slides={step.lesson} />}
                      <motion.section className="gd-card gd-idea" variants={item}>
                        <span className="gd-badge">In short</span>
                        <p>{step.learn}</p>
                      </motion.section>
                      {step.guess && <GuessCard guess={step.guess} />}
                      <Findings title="What I found" lines={step.findings} />
                      <Visual stage={shown} view={view} />
                      {step.demo && <DemoCard demo={step.demo} />}
                      {step.story && <StoryCard story={step.story} />}
                      {step.decisions.map((d) => (
                        <DecisionCard key={d.key} decision={d} value={choices[d.key] ?? d.recommended}
                          onChange={(v) => setChoices((c) => ({ ...c, [d.key]: v }))} />
                      ))}
                      <motion.button type="button" className="gd-primary gd-big" onClick={submit} disabled={!!busy}
                        variants={item} whileHover={{ scale: 1.03 }} whileTap={{ scale: 0.97 }}>
                        Confirm and run <ArrowRight size={19} />
                      </motion.button>
                    </motion.div>
                  )}

                  {!step && done && (
                    <motion.div className="gd-stack" variants={list} initial="hidden" animate="show">
                      <Findings title="What was done" lines={done.outcome.done} />
                      <Visual stage={shown} view={view} />
                      {done.decisions.length > 0 && (
                        <motion.section className="gd-card" variants={item}>
                          <h3>Your decisions, and why</h3>
                          {done.decisions.map((d) => (
                            <details key={d.prompt}>
                              <summary>{d.prompt} <b>{[d.label ?? d.chosen].flat().join(", ") || "none"}</b></summary>
                              <p>{d.why}</p>
                            </details>
                          ))}
                        </motion.section>
                      )}
                      {view.quiz[shown] && results.length === 0
                        ? <p className="gd-hint">You have answered this stage's question.</p>
                        : done.outcome.quiz.map((q) => <QuizCard key={q.question} quiz={q} onAnswer={answer} />)}
                      <div className="gd-actions">
                        <button type="button" className="gd-secondary" onClick={redo}><RotateCcw size={16} /> Redo from here</button>
                        <motion.button type="button" className="gd-primary" onClick={() => display(view, next)} whileHover={{ scale: 1.04 }}>
                          {next ? `Next: ${THEMES[next].label}` : "See your results"} <ArrowRight size={18} />
                        </motion.button>
                      </div>
                    </motion.div>
                  )}
                </div>
              )}
            </motion.div>
          </AnimatePresence>
        </main>
        <AnimatePresence>{busy && <Loader text={busy} />}</AnimatePresence>
      </div>
    </MotionConfig>
  );
};

export default GuidePage;
