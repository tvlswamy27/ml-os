import * as React from "react";
import { AnimatePresence, motion } from "framer-motion";
import { ArrowLeft, ArrowRight, Check, GraduationCap, HelpCircle, Lightbulb, Sparkles, X } from "lucide-react";
import type { Decision, Guess, ProjectView, Quiz, Slide } from "./api";
import { item, list } from "./theme";

/** The teacher: a few short slides, each with a real-world example on request and words to know. */
export const Lesson: React.FC<{ slides: Slide[] }> = ({ slides }) => {
  const [at, setAt] = React.useState(0);
  const [example, setExample] = React.useState<Record<number, boolean>>({});
  const [term, setTerm] = React.useState<string | null>(null);
  const [beginner, setBeginner] = React.useState(() => localStorage.getItem("pp-beginner") === "1");
  const [other, setOther] = React.useState<Record<number, boolean>>({}); // the other wording, per slide
  const s = slides[at];
  if (!s) return null;
  const last = at === slides.length - 1;
  const go = (to: number) => { setAt(to); setTerm(null); };
  const toggleBeginner = () => { localStorage.setItem("pp-beginner", beginner ? "0" : "1"); setBeginner(!beginner); };
  const plain = !!s.simple;
  // Beginner mode leads with the plain wording; otherwise it is offered on request.
  const main = beginner && plain && !other[at] ? s.simple : s.text;
  const extra = !beginner && plain && other[at] ? s.simple : null;
  return (
    <motion.section className="gd-card gd-lesson" variants={item} aria-label="Lesson">
      <div className="gd-lesson-top">
        <span className="gd-badge"><GraduationCap size={14} /> Lesson {at + 1} of {slides.length}</span>
        <button type="button" className={`gd-toggle ${beginner ? "on" : ""}`} role="switch" aria-checked={beginner} onClick={toggleBeginner}>
          <i /> Explain like I'm new
        </button>
      </div>
      <AnimatePresence mode="wait">
        <motion.div key={at} initial={{ opacity: 0, x: 24 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -24 }} transition={{ duration: 0.2 }}>
          <h3>{s.title}</h3>
          <p>{main}</p>
          {extra && <p className="gd-simpler"><b>In plain words:</b> {extra}</p>}
          <div className="gd-helprow">
          {plain && (
            <button type="button" className="gd-link" onClick={() => setOther({ ...other, [at]: !other[at] })}>
              <HelpCircle size={15} /> {beginner ? (other[at] ? "Back to the simple version" : "Show the full explanation")
                : other[at] ? "Hide the simpler version" : "I didn't get it. Explain it simpler"}
            </button>
          )}
          {s.example && (
              <button type="button" className="gd-reveal" onClick={() => setExample({ ...example, [at]: !example[at] })} aria-expanded={!!example[at]}>
                <Lightbulb size={16} /> {example[at] ? "Hide the example" : "Show me a real-world example"}
              </button>
          )}
          </div>
          {s.example && (
            <>
              <AnimatePresence>
                {example[at] && (
                  <motion.p className="gd-example" initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: "auto" }} exit={{ opacity: 0, height: 0 }}>
                    {s.example}
                  </motion.p>
                )}
              </AnimatePresence>
            </>
          )}
          {s.terms.length > 0 && (
            <div className="gd-terms">
              <small>Words to know:</small>
              {s.terms.map(([name]) => (
                <button type="button" key={name} className={term === name ? "on" : ""} onClick={() => setTerm(term === name ? null : name)}>{name}</button>
              ))}
              {term && <p>{s.terms.find(([name]) => name === term)?.[1]}</p>}
            </div>
          )}
        </motion.div>
      </AnimatePresence>
      <div className="gd-lesson-nav">
        <button type="button" onClick={() => go(at - 1)} disabled={at === 0} aria-label="Previous lesson"><ArrowLeft size={16} /></button>
        <span>{slides.map((_, i) => <i key={i} className={i === at ? "on" : i < at ? "seen" : ""} />)}</span>
        {last
          ? <small>Now see what is in your data</small>
          : <button type="button" onClick={() => go(at + 1)}>Next <ArrowRight size={16} /></button>}
      </div>
    </motion.section>
  );
};

/** Guess a number before it is shown, which makes the real one memorable. */
export const GuessCard: React.FC<{ guess: Guess }> = ({ guess }) => {
  const [value, setValue] = React.useState(50);
  const [shown, setShown] = React.useState(false);
  const gap = Math.abs(value - guess.answer);
  return (
    <motion.section className="gd-card gd-guess" variants={item}>
      <span className="gd-badge">Guess first</span>
      <h3>{guess.question}</h3>
      <div className="gd-slider">
        <input type="range" min={0} max={100} value={value} disabled={shown} onChange={(e) => setValue(Number(e.target.value))}
          aria-label="Your guess" />
        <b>{value}</b>
      </div>
      {!shown && <button type="button" className="gd-secondary" onClick={() => setShown(true)}>Lock in my guess</button>}
      <AnimatePresence>
        {shown && (
          <motion.p className="gd-explain" initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: "auto" }}>
            <strong>{gap <= 3 ? "Spot on! " : gap <= 10 ? "Close! " : "Surprised? "}</strong>
            You guessed {value}. {guess.reveal}
          </motion.p>
        )}
      </AnimatePresence>
    </motion.section>
  );
};

export const Findings: React.FC<{ title: string; lines: string[] }> = ({ title, lines }) => (
  <section className="gd-card">
    <h3>{title}</h3>
    <motion.ul className="gd-findings" variants={list} initial="hidden" animate="show">
      {lines.map((line, i) => (
        <motion.li key={i} variants={item} className={/^(WARNING|PROBLEM)/.test(line) ? "gd-warn" : ""}>
          <span className="gd-dot" />
          {line}
        </motion.li>
      ))}
    </motion.ul>
  </section>
);

export const DecisionCard: React.FC<{
  decision: Decision;
  value: string | string[];
  onChange: (value: string | string[]) => void;
}> = ({ decision, value, onChange }) => {
  const picked = Array.isArray(value) ? value : [value];
  const recommended = Array.isArray(decision.recommended) ? decision.recommended : [decision.recommended];
  const toggle = (option: string) => {
    if (!decision.multiple) return onChange(option);
    onChange(picked.includes(option) ? picked.filter((v) => v !== option) : [...picked, option]);
  };
  return (
    <motion.section className="gd-card" variants={item}>
      <h3>{decision.prompt}</h3>
      <p className="gd-why"><Sparkles size={16} /> {decision.why}</p>
      {decision.multiple && <p className="gd-hint">Pick any number, or none.</p>}
      <div className="gd-options" role={decision.multiple ? "group" : "radiogroup"} aria-label={decision.prompt}>
        {decision.options.map((option) => {
          const on = picked.includes(option.value);
          return (
            <motion.button
              type="button"
              key={option.value}
              role={decision.multiple ? "checkbox" : "radio"}
              aria-checked={on}
              className={`gd-option ${on ? "on" : ""}`}
              whileHover={{ y: -3 }}
              whileTap={{ scale: 0.97 }}
              onClick={() => toggle(option.value)}
            >
              <span className="gd-tick">{on && <Check size={13} strokeWidth={3} />}</span>
              <span>{option.label}</span>
              {recommended.includes(option.value) && <em>recommended</em>}
            </motion.button>
          );
        })}
        {decision.options.length === 0 && <p className="gd-hint">Nothing to choose here.</p>}
      </div>
      <AnimatePresence mode="wait">
        {decision.options.filter((o) => picked.includes(o.value) && o.hint).slice(0, 1).map((o) => (
          <motion.p key={o.value} className="gd-meaning" initial={{ opacity: 0, y: -6 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }}>
            <b>In real life:</b> {o.hint}
          </motion.p>
        ))}
      </AnimatePresence>
    </motion.section>
  );
};

const Burst: React.FC = () => (
  <span className="gd-burst" aria-hidden>
    {Array.from({ length: 18 }, (_, i) => {
      const angle = (i / 18) * Math.PI * 2;
      const distance = 60 + (i % 3) * 28;
      return (
        <motion.i
          key={i}
          style={{ background: ["#f472b6", "#fbbf24", "#34d399", "#60a5fa", "#a78bfa"][i % 5] }}
          initial={{ x: 0, y: 0, opacity: 1, scale: 1 }}
          animate={{ x: Math.cos(angle) * distance, y: Math.sin(angle) * distance, opacity: 0, scale: 0.4 }}
          transition={{ duration: 0.9, ease: "easeOut" }}
        />
      );
    })}
  </span>
);

export const QuizCard: React.FC<{ quiz: Quiz; onAnswer: (correct: boolean) => void }> = ({ quiz, onAnswer }) => {
  const [chosen, setChosen] = React.useState<number | null>(null);
  const [again, setAgain] = React.useState(false);
  const answered = chosen !== null;
  const wrong = answered && chosen !== quiz.answer;
  const trap = wrong ? quiz.traps?.[chosen] : undefined;
  return (
    <motion.section className="gd-card gd-quiz" variants={item}>
      <span className="gd-badge">Check yourself</span>
      <h3>{quiz.question}</h3>
      <div className="gd-answers">
        {quiz.options.map((text, i) => {
          const state = !answered ? "" : i === quiz.answer ? "right" : i === chosen ? "wrong" : "dim";
          return (
            <motion.button
              type="button"
              key={i}
              disabled={answered}
              className={`gd-answer ${state}`}
              whileHover={answered ? undefined : { x: 6 }}
              animate={state === "wrong" ? { x: [0, -10, 10, -6, 6, 0] } : {}}
              onClick={() => { setChosen(i); onAnswer(i === quiz.answer); }}
            >
              {state === "right" ? <Check size={17} /> : state === "wrong" ? <X size={17} /> : <b>{i + 1}</b>}
              {text}
              {state === "right" && chosen === quiz.answer && <Burst />}
            </motion.button>
          );
        })}
      </div>
      <AnimatePresence>
        {answered && (
          <motion.p className="gd-explain" initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: "auto" }}>
            <strong>{chosen === quiz.answer ? "Correct! " : "Not quite. "}</strong>
            {quiz.explanation}
          </motion.p>
        )}
      </AnimatePresence>
      {trap && (
        <p className="gd-coach"><b>Why that answer is tempting:</b> {trap}</p>
      )}
      {wrong && quiz.again && !again && (
        <button type="button" className="gd-secondary" onClick={() => setAgain(true)}>Try a similar one</button>
      )}
      {again && quiz.again && <QuizCard quiz={quiz.again} onAnswer={() => undefined} />}
    </motion.section>
  );
};

const Bar: React.FC<{ label: string; value: number; share: number; strong?: boolean }> = (p) => (
  <div className={`gd-bar ${p.strong ? "strong" : ""}`}>
    <span>{p.label}</span>
    <div>
      <motion.i initial={{ width: 0 }} animate={{ width: `${Math.max(2, p.share * 100)}%` }} transition={{ duration: 1, ease: "easeOut" }} />
    </div>
    <b>{p.value.toPrecision(3)}</b>
  </div>
);

/** Animated pictures for the stages that produce numbers. */
export const Visual: React.FC<{ stage: string; view: ProjectView }> = ({ stage, view }) => {
  if (stage === "model" && view.scores.length) {
    const top = Math.max(...view.scores.map((s) => Math.abs(s.score))) || 1;
    const lower = view.metric === "mae" || view.metric === "rmse";
    return (
      <section className="gd-card">
        <h3>Model race <small>{lower ? "shorter is better" : "longer is better"}</small></h3>
        {view.scores.map((s) => (
          <Bar key={s.name} label={s.name} value={s.score} share={Math.abs(s.score) / top} strong={s.chosen} />
        ))}
      </section>
    );
  }
  if (stage === "evaluate" && Object.keys(view.metrics).length) {
    const used = view.importance.filter(([, v]) => v > 0).slice(0, 6);
    const top = used[0]?.[1] || 1;
    return (
      <section className="gd-card">
        <h3>Final exam results</h3>
        <div className="gd-rings">
          {Object.entries(view.metrics).map(([name, value]) => {
            const unit = !["mae", "rmse"].includes(name) && value >= 0 && value <= 1;
            return (
              <figure key={name}>
                {unit && (
                  <svg viewBox="0 0 42 42">
                    <circle cx="21" cy="21" r="17" />
                    <motion.circle cx="21" cy="21" r="17" className="fill" initial={{ pathLength: 0 }}
                      animate={{ pathLength: value }} transition={{ duration: 1.2, ease: "easeOut" }} />
                  </svg>
                )}
                <b>{unit ? `${Math.round(value * 100)}%` : value.toPrecision(3)}</b>
                <figcaption>{name.replace(/_/g, " ")}</figcaption>
              </figure>
            );
          })}
        </div>
        {used.length > 0 && <h4>What the model relies on</h4>}
        {used.map(([name, value]) => <Bar key={name} label={name} value={value} share={value / top} />)}
      </section>
    );
  }
  return null;
};
