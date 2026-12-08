import * as React from "react";
import { Link } from "react-router-dom";
import { MotionConfig, motion } from "framer-motion";
import { ArrowLeft } from "lucide-react";
import { THEMES, item, list, themeStyle } from "../pages/guide/theme";
import "../pages/guide/guide.css";

/** Sign-in and account pages, in the same look as the guide. */
export const AuthShell: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <MotionConfig reducedMotion="user">
    <div className="gd-root gd-auth" style={themeStyle(THEMES.problem)}>
      <div className="gd-blobs" aria-hidden><i /><i /><i /></div>
      <header className="gd-header">
        <Link to="/" className="gd-logo"><span>ML</span> OS Guide</Link>
        <Link to="/" className="gd-home-link"><ArrowLeft size={16} /> Home</Link>
      </header>
      <main>
        <motion.div className="gd-home" variants={list} initial="hidden" animate="show">
          <motion.h1 variants={item}>Solve a real data science problem.<br /><span>Understand every step.</span></motion.h1>
          <motion.div className="gd-journey" variants={list}>
            {Object.entries(THEMES).map(([key, t]) => (
              <motion.div key={key} variants={item} style={themeStyle(t)} whileHover={{ y: -8, rotate: -3 }}>
                <t.icon size={22} />
                <span>{t.label}</span>
              </motion.div>
            ))}
          </motion.div>
        </motion.div>
        <motion.div className="gd-auth-form" initial={{ opacity: 0, y: 24 }} animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.25 }}>
          {children}
        </motion.div>
      </main>
    </div>
  </MotionConfig>
);
