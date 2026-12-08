import * as React from "react";
import { Link, useLocation } from "react-router-dom";
import { MotionConfig, motion } from "framer-motion";
import { ArrowRight, Download } from "lucide-react";
import { THEMES, item, list, themeStyle } from "./guide/theme";
import "./guide/guide.css";

// What happens at each of the guide's nine stages. Keys match THEMES.
const STAGES = [
  { key: "problem", title: "Understand the problem", does: "Reads your file and suggests which column to predict.", decide: "What you are predicting, and why." },
  { key: "task", title: "Define success", does: "Works out the kind of task and explains how it should be scored.", decide: "Which mistake hurts more." },
  { key: "data", title: "Understand the data", does: "Finds duplicates, mixed spellings and placeholder codes such as 9999.", decide: "What to clean, and how." },
  { key: "split", title: "Set aside a test set", does: "Holds rows back so the final score is honest.", decide: "How much data to hold back." },
  { key: "prepare", title: "Prepare the data", does: "Points out columns to leave out and gaps to fill.", decide: "Which columns stay, and how gaps are filled." },
  { key: "features", title: "Engineer features", does: "Suggests new inputs built from your columns.", decide: "Which new features to add." },
  { key: "model", title: "Train and compare models", does: "Compares models against a simple baseline, the score to beat.", decide: "Which model to keep." },
  { key: "evaluate", title: "Evaluate on the test set", does: "Scores your model on rows it has never seen.", decide: "For yes/no predictions, the cut-off for flagging a case." },
  { key: "recommend", title: "Explain and recommend", does: "Shows which inputs matter most and what they cannot prove.", decide: "What you would tell the business." },
];

const TAKEAWAYS = [
  ["Project report", "Your problem, every decision and the results, as a Word document."],
  ["Interview notes", "Questions and answers drawn from your own project, as a Word document."],
  ["Trained model", "Score new CSV files with it, or retrain it with the included script."],
];

const reveal = { initial: "hidden", whileInView: "show", viewport: { once: true, margin: "-60px" }, variants: list } as const;

const Start: React.FC = () => (
  <div className="gd-start">
    <Link to="/signup" className="gd-primary">Get started <ArrowRight size={18} /></Link>
    <Link to="/login" className="gd-secondary">Sign in</Link>
  </div>
);

export const Home: React.FC = () => {
  const { hash } = useLocation();
  React.useEffect(() => {
    if (hash) document.getElementById(hash.slice(1))?.scrollIntoView({ behavior: "smooth" });
  }, [hash]);

  return (
    <MotionConfig reducedMotion="user">
      <div className="gd-root gd-landing" style={themeStyle(THEMES.problem)}>
        <div className="gd-blobs" aria-hidden><i /><i /><i /></div>
        <header className="gd-header">
          <Link to="/" className="gd-logo"><span>Prism</span>Path</Link>
          <nav>
            <a href="#stage-1">How it works</a>
            <Link to="/login">Sign in</Link>
          </nav>
        </header>

        <main>
          <motion.div className="gd-home" variants={list} initial="hidden" animate="show">
            <motion.h1 variants={item}>Solve a real data science problem.<br /><span>Understand every step.</span></motion.h1>
            <motion.p variants={item}>Bring a CSV and a question. PrismPath takes you through nine stages, explains each one, and leaves the decisions to you.</motion.p>
            <motion.div variants={item}><Start /></motion.div>
            <motion.div className="gd-journey" variants={list}>
              {STAGES.map(({ key }, i) => {
                const t = THEMES[key];
                return (
                  <motion.a key={key} href={`#stage-${i + 1}`} variants={item} style={themeStyle(t)} whileHover={{ y: -8, rotate: -3 }}>
                    <t.icon size={22} />
                    <span>{t.label}</span>
                  </motion.a>
                );
              })}
            </motion.div>
          </motion.div>

          <motion.section className="gd-steps" {...reveal}>
            <motion.h2 variants={item}>Every stage works the same way</motion.h2>
            <motion.p variants={item}>Learn the idea, see what was found in your data, make the decision, then check yourself with a question.</motion.p>
          </motion.section>

          <ol className="gd-timeline">
            {STAGES.map((s, i) => {
              const t = THEMES[s.key];
              return (
                <motion.li key={s.key} id={`stage-${i + 1}`} style={themeStyle(t)}
                  initial={{ opacity: 0, x: i % 2 ? 40 : -40 }} whileInView={{ opacity: 1, x: 0 }} viewport={{ once: true }}>
                  <span><t.icon size={24} /></span>
                  <div className="gd-card">
                    <small>Stage {i + 1}</small>
                    <h3>{s.title}</h3>
                    <dl>
                      <dt>PrismPath</dt><dd>{s.does}</dd>
                      <dt>You decide</dt><dd>{s.decide}</dd>
                    </dl>
                  </div>
                </motion.li>
              );
            })}
          </ol>

          <motion.section className="gd-steps" {...reveal}>
            <motion.h2 variants={item}>What you leave with</motion.h2>
            <motion.div className="gd-takeaways" variants={list}>
              {TAKEAWAYS.map(([title, text]) => (
                <motion.div key={title} className="gd-card" variants={item} whileHover={{ y: -6 }}>
                  <Download size={22} />
                  <h3>{title}</h3>
                  <p>{text}</p>
                </motion.div>
              ))}
            </motion.div>
          </motion.section>

          <motion.section className="gd-steps" {...reveal}>
            <motion.h2 variants={item}>Ready to solve one?</motion.h2>
            <motion.p variants={item}>Use your own CSV, or try the sample customer data.</motion.p>
            <motion.div variants={item}><Start /></motion.div>
          </motion.section>
        </main>
      </div>
    </MotionConfig>
  );
};

export default Home;
