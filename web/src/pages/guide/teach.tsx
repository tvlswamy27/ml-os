import * as React from "react";
import { AnimatePresence, motion } from "framer-motion";
import { BookOpen, Check, ChevronRight, Mic, MicOff, Pause, Play, RotateCcw } from "lucide-react";
import type { Demo } from "./api";
import { item } from "./theme";

/** A real company that got this wrong. Closed until clicked. */
export const StoryCard: React.FC<{ story: { title: string; what: string; lesson: string; source: string } }> = ({ story }) => {
  const [open, setOpen] = React.useState(false);
  return (
    <motion.section className="gd-card gd-story" variants={item}>
      <button type="button" onClick={() => setOpen(!open)} aria-expanded={open}>
        <span className="gd-badge"><BookOpen size={14} /> Real-world story</span>
        <strong>{story.title}</strong>
        <ChevronRight size={18} className={open ? "turn" : ""} />
      </button>
      <AnimatePresence>
        {open && (
          <motion.div initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: "auto" }} exit={{ opacity: 0, height: 0 }}>
            <p>{story.what}</p>
            <p className="gd-takeaway"><b>What to take from it:</b> {story.lesson}</p>
            <small>Source: {story.source}</small>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.section>
  );
};

const FOLDS = 5;

/** Five boxes take turns as the practice exam while the rest are used for learning. */
const FoldsDemo: React.FC<{ rows: number }> = ({ rows }) => {
  const [round, setRound] = React.useState(0);
  const [playing, setPlaying] = React.useState(true);
  React.useEffect(() => {
    if (!playing) return;
    const id = window.setInterval(() => setRound((r) => (r + 1) % FOLDS), 1700);
    return () => window.clearInterval(id);
  }, [playing]);
  const each = Math.max(1, Math.round((rows * 0.8) / FOLDS));
  return (
    <section className="gd-card gd-demo">
      <span className="gd-badge">Try it</span>
      <h3>Practice exams, in rotation</h3>
      <p>Your training rows are cut into {FOLDS} equal boxes. Each round, one box is hidden as the practice exam and the model learns from the other four.</p>
      <div className="gd-folds" role="group" aria-label="Rounds">
        {Array.from({ length: FOLDS }, (_, i) => (
          <button type="button" key={i} className={i === round ? "test" : ""} onClick={() => { setPlaying(false); setRound(i); }}
            aria-pressed={i === round}>
            <motion.span layout>{i === round ? "Practice exam" : "Learn"}</motion.span>
            <small>about {each.toLocaleString()} rows</small>
          </button>
        ))}
      </div>
      <p className="gd-demo-note">
        Round {round + 1} of {FOLDS}: learn from {(each * (FOLDS - 1)).toLocaleString()} rows, practise on {each.toLocaleString()}.
        After five rounds every row has been in a practice exam once, and the five scores are averaged.
      </p>
      <button type="button" className="gd-secondary" onClick={() => setPlaying(!playing)}>
        {playing ? <><Pause size={15} /> Pause</> : <><Play size={15} /> Play</>}
      </button>
    </section>
  );
};

const Meter: React.FC<{ label: string; value: number; of: number; tone: string; note: string }> = ({ label, value, of, tone, note }) => (
  <div className="gd-meter">
    <span>{label}</span>
    <div><motion.i className={tone} animate={{ width: `${of ? Math.max(1.5, (value / of) * 100) : 0}%` }} transition={{ type: "spring", stiffness: 140, damping: 20 }} /></div>
    <b>{value.toLocaleString()}</b>
    <small>{note}</small>
  </div>
);

/** Slide the cut-off and watch real cases caught, real cases missed and false alarms trade off. */
const ThresholdDemo: React.FC<{ demo: Extract<Demo, { kind: "threshold" }> }> = ({ demo }) => {
  const { points, positives, total } = demo;
  const [at, setAt] = React.useState(Math.floor(points.length / 3));
  const p = points[at];
  const flagged = p.tp + p.fp;
  return (
    <section className="gd-card gd-demo">
      <span className="gd-badge">Try it</span>
      <h3>How sure should the model be before it flags a case?</h3>
      <p>This uses your own data, scored by practice exams, so the sealed test rows are still untouched. Drag the slider and watch the trade-off.</p>
      <div className="gd-slider">
        <small>Flag more</small>
        <input type="range" min={0} max={points.length - 1} value={at} onChange={(e) => setAt(Number(e.target.value))}
          aria-label="Cut-off probability" aria-valuetext={`Cut-off ${p.t.toFixed(2)}`} />
        <small>Flag fewer</small>
        <b>{p.t.toFixed(2)}</b>
      </div>
      <Meter label="Real cases caught" value={p.tp} of={positives} tone="good" note={`of ${positives.toLocaleString()} real cases`} />
      <Meter label="Real cases missed" value={p.fn} of={positives} tone="bad" note="slipped through" />
      <Meter label="False alarms" value={p.fp} of={Math.max(flagged, 1)} tone="warn" note={`of ${flagged.toLocaleString()} flagged`} />
      <p className="gd-demo-note">
        At {p.t.toFixed(2)} the model flags {flagged.toLocaleString()} of {total.toLocaleString()} rows. It catches {p.tp.toLocaleString()} of the
        {" "}{positives.toLocaleString()} real cases ({positives ? Math.round((p.tp / positives) * 100) : 0}%) and raises {p.fp.toLocaleString()} false alarms.
      </p>
    </section>
  );
};

export const DemoCard: React.FC<{ demo: Demo }> = ({ demo }) =>
  demo.kind === "folds" ? <FoldsDemo rows={demo.rows} /> : <ThresholdDemo demo={demo} />;

// ---------------------------------------------------------------------------------------------
// Mock interview: answer in your own words, then compare with the model answer.
// ---------------------------------------------------------------------------------------------

const STOP = new Set("that this with from have were your their which there about into than then them they what when will would could should also each more most some such only over very been being does done made make used using just like".split(" "));
const words = (text: string) => (text.toLowerCase().match(/[a-z0-9.%]+/g) ?? []).map((w) => w.replace(/\.$/, "")).filter((w) => w.length > 3 && !STOP.has(w));

/** The model answer split into ideas, each marked as covered when most of its key words appear in the learner's answer. */
export const keyPoints = (model: string, answer: string) => {
  const said = new Set(words(answer));
  return model.split(/(?<=[.!?])\s+(?=[A-Z'‘])/).map((s) => s.trim()).filter(Boolean).map((text) => {
    const key = [...new Set(words(text))];
    return { text, covered: key.length > 0 && key.filter((w) => said.has(w)).length / key.length >= 0.4 };
  });
};

interface Recognition { start(): void; stop(): void; onresult: ((e: any) => void) | null; onend: (() => void) | null; continuous: boolean; interimResults: boolean; lang: string }

const MockInterview: React.FC<{ cards: [string, string][]; onClose: () => void }> = ({ cards, onClose }) => {
  const [at, setAt] = React.useState(0);
  const [answer, setAnswer] = React.useState("");
  const [compare, setCompare] = React.useState(false);
  const [ticks, setTicks] = React.useState<boolean[]>([]);
  const [score, setScore] = React.useState<[number, number][]>([]);
  const [listening, setListening] = React.useState(false);
  const recognition = React.useRef<Recognition | null>(null);
  const Speech = (window as any).SpeechRecognition ?? (window as any).webkitSpeechRecognition;
  const finished = at >= cards.length;
  const [question, model] = cards[at] ?? ["", ""];
  const points = React.useMemo(() => keyPoints(model, answer), [model, compare]); // eslint-disable-line react-hooks/exhaustive-deps

  React.useEffect(() => () => recognition.current?.stop(), []);

  const listen = () => {
    if (listening) { recognition.current?.stop(); return; }
    const r: Recognition = new Speech();
    r.continuous = true; r.interimResults = false; r.lang = "en-US";
    const before = answer;
    r.onresult = (e: any) => setAnswer(`${before} ${Array.from(e.results as ArrayLike<any>).map((x: any) => x[0].transcript).join(" ")}`.trim());
    r.onend = () => setListening(false);
    recognition.current = r; r.start(); setListening(true);
  };
  const reveal = () => { recognition.current?.stop(); setTicks(points.map((p) => p.covered)); setCompare(true); };
  const next = () => {
    setScore([...score, [ticks.filter(Boolean).length, points.length]]);
    setAt(at + 1); setAnswer(""); setCompare(false); setTicks([]);
  };
  const covered = score.reduce((s, [c]) => s + c, 0), possible = score.reduce((s, [, p]) => s + p, 0);

  return (
    <motion.section className="gd-card gd-mock" variants={item} initial="hidden" animate="show">
      <div className="gd-mock-head">
        <span className="gd-badge">Mock interview</span>
        <button type="button" onClick={onClose}>Close</button>
      </div>
      {finished ? (
        <div className="gd-mock-done">
          <h3>Interview finished</h3>
          <p>You covered <b>{covered} of {possible}</b> key ideas across {cards.length} questions ({possible ? Math.round((covered / possible) * 100) : 0}%).</p>
          <p className="gd-hint">Re-run it a few days later. Answers get shorter and clearer with practice.</p>
          <button type="button" className="gd-secondary" onClick={() => { setAt(0); setScore([]); }}><RotateCcw size={15} /> Start again</button>
        </div>
      ) : (
        <>
          <small>Question {at + 1} of {cards.length}</small>
          <h3>{question}</h3>
          {!compare ? (
            <>
              <textarea value={answer} onChange={(e) => setAnswer(e.target.value)} rows={5} aria-label="Your answer"
                placeholder="Answer as you would in an interview. Type it, or use the microphone." />
              <div className="gd-actions">
                {Speech && (
                  <button type="button" className={`gd-secondary ${listening ? "live" : ""}`} onClick={listen}>
                    {listening ? <><MicOff size={16} /> Stop</> : <><Mic size={16} /> Speak</>}
                  </button>
                )}
                <button type="button" className="gd-primary" onClick={reveal} disabled={!answer.trim()}>Compare with the model answer</button>
              </div>
            </>
          ) : (
            <>
              <p className="gd-hint">Ideas in the model answer. I ticked the ones your answer seems to cover; change any tick that is wrong.</p>
              <ul className="gd-points">
                {points.map((p, i) => (
                  <li key={i}>
                    <label>
                      <input type="checkbox" checked={ticks[i] ?? false} onChange={() => setTicks(ticks.map((t, j) => (j === i ? !t : t)))} />
                      <span className="gd-tick">{ticks[i] && <Check size={13} strokeWidth={3} />}</span>
                      {p.text}
                    </label>
                  </li>
                ))}
              </ul>
              <p className="gd-demo-note">Covered {ticks.filter(Boolean).length} of {points.length}.</p>
              <div className="gd-actions">
                <span />
                <button type="button" className="gd-primary" onClick={next}>{at + 1 === cards.length ? "Finish" : "Next question"}</button>
              </div>
            </>
          )}
        </>
      )}
    </motion.section>
  );
};
export { MockInterview };
