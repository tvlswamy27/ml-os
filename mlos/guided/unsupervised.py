"""
Stages for problems with no answer column: finding groups, spotting unusual rows and
simplifying many columns into a few.

They share the first three and last stages with every other goal (see flows.py); what
differs is how the problem is framed, which methods are compared and how results are judged.
With no answer key, "good" means: the structure is clear, stable when the data changes,
and makes sense to a person who knows the subject.
"""

import numpy as np
import pandas as pd
from sklearn.decomposition import PCA
from sklearn.metrics import (
    adjusted_rand_score,
    average_precision_score,
    calinski_harabasz_score,
    davies_bouldin_score,
    f1_score,
    normalized_mutual_info_score,
    precision_score,
    recall_score,
    silhouette_score,
)

from mlos.guided import report
from mlos.guided.pipeline import CLUSTERERS, DETECTORS, SEED, Detector, Grouper, attach, build_unsupervised, preprocessor
from mlos.guided.project import Decision, Outcome, Quiz, Step
from mlos.guided.stages import NAMES, VERDICTS, is_number, modelling_rows, options

SAMPLE = 2000  # rows used when comparing methods; the final fit uses every row


def prepared(project):
    """(cleaned rows, fitted preprocessor, numeric matrix). The same preparation the saved model applies."""
    frame = modelling_rows(project)
    pre = preprocessor(project.values["config"]).fit(frame)
    return frame, pre, np.asarray(pre.transform(frame), dtype=float)


def sample_rows(count, size=SAMPLE, seed=SEED):
    if count <= size:
        return np.arange(count)
    return np.sort(np.random.default_rng(seed).choice(count, size, replace=False))


def two_dimensions(X):
    if X.shape[1] < 2:
        return np.column_stack([X[:, 0], np.zeros(len(X))])
    return PCA(2, random_state=SEED).fit_transform(X)


def scatter(X, labels, groups):
    """Points for the picture on the results screen: at most 600, in two dimensions."""
    xy = two_dimensions(X)
    rows = sample_rows(len(X), 600)
    return {"kind": "scatter", "groups": groups,
            "points": [[round(float(xy[i, 0]), 3), round(float(xy[i, 1]), 3), int(labels[i])] for i in rows]}


def lines(x, series, note="", marker=None):
    return {"kind": "lines", "x": [str(v) for v in x], "note": note, "marker": marker,
            "series": [{"name": name, "values": [None if v is None or not np.isfinite(v) else round(float(v), 4) for v in values],
                        "style": style} for name, values, style in series]}


def input_names(project, frame):
    config = project.values["config"]
    return [c for c in config["numeric"] if c in frame] + [c for c in config["categorical"] if c in frame]


def save_results(project, frame, extra):
    table = project.data.loc[frame.index].copy()
    for name, values in extra.items():
        table[name] = values
    report.save_results(project, table)


def reference_notes(project, frame, labels, names):
    """How the groups line up with a column the learner already trusts."""
    reference = project.values.get("reference")
    if not reference:
        return []
    truth = frame[reference].astype(str)
    notes = [f"Agreement with '{reference}': adjusted Rand index {adjusted_rand_score(truth, labels):.2f}, "
             f"normalised mutual information {normalized_mutual_info_score(truth, labels):.2f} (0 = unrelated, 1 = identical)."]
    for group in sorted(set(labels)):
        inside = truth[labels == group].value_counts(normalize=True)
        notes.append(f"{names[group]}: mostly {reference} = {inside.index[0]} ({inside.iloc[0]:.0%})")
    return notes


# ---------------------------------------------------------------------------------------------
# Stage 2: frame the task
# ---------------------------------------------------------------------------------------------

class ClusterTask:
    key = "task"

    def step(self, project):
        frame = project.data
        reference = project.values.get("reference")
        findings = [f"{len(frame)} rows will be sorted into groups of similar rows.",
                    "There is no answer key, so a grouping cannot be 'right'. It can be clear, stable and useful."]
        if reference:
            findings.append(f"'{reference}' is not used for grouping. Afterwards we check whether the groups line up with it.")
        return Step(
            self.key, "Frame the task and define success",
            "Decide how many groups you could realistically act on.",
            findings,
            [Decision("kmax", "What is the largest number of groups you could act on?",
                      "Ten groups that nobody can tell apart help no one. A marketing team may run three or four different "
                      "campaigns; a scientist may want more. We will look for the best count up to this limit.",
                      options(("4", "Up to 4"), ("6", "Up to 6"), ("8", "Up to 8"), ("10", "Up to 10")), "6")],
            "Clustering puts similar rows together without being told what the groups are. The number of groups is a choice "
            "you make with the data's help. Success means groups that are well separated, stay the same when the data is "
            "resampled, and that a person can describe in a sentence.",
        )

    def apply(self, project, choices):
        project.values.update(task="cluster", metric="silhouette", kmax=int(choices["kmax"]))
        return Outcome(
            [f"Task: find between 2 and {choices['kmax']} groups.",
             "Groups will be compared with the silhouette score: for each row, how much closer it is to its own group "
             "than to the next nearest one (1 is perfect, near 0 means groups overlap)."],
            [Quiz("There is no answer column. How can you tell whether a grouping is any good?",
                  ["Compare it with the correct answers", "Check that groups are well separated, stable, and meaningful to someone who knows the subject",
                   "A grouping with more groups is always better"], 1,
                  "Without an answer key you judge structure (separation), stability (does it survive resampling) and usefulness.")],
            [("Which metric did you use and why?",
              "Silhouette score, because there are no true labels. It measures how well separated the groups are. "
              "I also checked stability by refitting on different parts of the data.")],
        )


class AnomalyTask:
    key = "task"

    def step(self, project):
        reference = project.values.get("reference")
        findings = [f"{len(project.data)} rows will be scored by how unusual they are.",
                    "'Unusual' means different from most rows. It does not mean wrong, fraudulent or faulty: a person has to decide that."]
        recommended = "0.02"
        if reference:
            counts = project.data[reference].astype(str).value_counts()
            rare = counts.index[-1]
            share = counts.iloc[-1] / counts.sum()
            findings.append(f"'{reference}' marks '{rare}' in {share:.1%} of rows. It will be used only to check the results, "
                            "never to find them.")
            recommended = min(("0.01", "0.02", "0.05", "0.1"), key=lambda v: abs(float(v) - share))
        return Step(
            self.key, "Frame the task and define success",
            "Decide how many rows you would be able to check by hand.",
            findings,
            [Decision("share", "What share of rows should be flagged as unusual?",
                      "Someone has to look at every flagged row. Flag too many and the reviewers drown; too few and real "
                      "problems slip through. If you know roughly how common the problem is, use that."
                      + (f" Your reference column suggests about {share:.1%}." if reference else ""),
                      options(("0.01", "1% of rows"), ("0.02", "2% of rows"), ("0.05", "5% of rows"),
                              ("0.1", "10% of rows")), recommended)],
            "Anomaly detection learns what 'normal' looks like and scores how far each row is from it. The share you flag "
            "is a business choice, not something the data can tell you.",
        )

    def apply(self, project, choices):
        share = float(choices["share"])
        has_reference = bool(project.values.get("reference"))
        project.values.update(task="anomaly", share=share, metric="average_precision" if has_reference else "stability")
        why = ("Detectors are ranked by average precision against your reference column, which they never saw."
               if has_reference else
               "With no known examples, detectors are compared by how consistent they are, since there is no answer key.")
        return Outcome(
            [f"Task: flag the {share:.0%} most unusual rows.", why],
            [Quiz("A model flags a transaction as unusual. What is the safest conclusion?",
                  ["It is fraud", "It differs from most transactions and deserves a look", "It is an error in the data"], 1,
                  "Unusual is not the same as wrong. Rare but legitimate cases are flagged too, and a person must decide.")],
            [("How did you decide how many rows to flag?",
              f"{share:.0%}, based on how many rows could realistically be reviewed"
              + (" and the share marked in the reference column." if has_reference else "."))],
        )


class ReduceTask:
    key = "task"

    def step(self, project):
        findings = [f"{len(project.data.columns)} columns will be combined into a smaller set of new columns, called components.",
                    "Each component is a blend of the original columns that captures as much of the variation as possible."]
        return Step(
            self.key, "Frame the task and define success",
            "Decide how much of the original information to keep.",
            findings,
            [Decision("variance", "How much of the original variation should be kept?",
                      "Keeping everything defeats the point; keeping too little throws away real signal. 90% is a common "
                      "choice. For a picture you only need two components, whatever share they keep.",
                      options(("0.8", "80%"), ("0.9", "90%"), ("0.95", "95%")), "0.9")],
            "Principal component analysis (PCA) finds the directions in which the data varies most and rewrites each row "
            "using only the first few. It is used to see structure in a plot, remove redundancy and speed up other models.",
        )

    def apply(self, project, choices):
        project.values.update(task="reduce", metric="explained_variance", variance=float(choices["variance"]))
        return Outcome(
            [f"Task: keep {float(choices['variance']):.0%} of the variation with as few components as possible.",
             "Success is measured by explained variance: the share of the original spread that the components keep."],
            [Quiz("Two of your columns say almost the same thing. What does PCA do with them?",
                  ["Keeps both exactly as they are", "Merges them mostly into one component", "Deletes one of them at random"], 1,
                  "Redundant columns move together, so one component can carry most of what both say.")],
            [("Why did you reduce dimensions and how much did you keep?",
              f"To simplify the data and see its structure. I kept {float(choices['variance']):.0%} of the variation.")],
        )


# ---------------------------------------------------------------------------------------------
# Stage 5: compare methods
# ---------------------------------------------------------------------------------------------

def stability(make, X, seed=SEED):
    """Fit on two different random parts, then see how often they agree on the same rows (adjusted Rand index)."""
    rng = np.random.default_rng(seed)
    first = rng.choice(len(X), int(len(X) * 0.6), replace=False)
    second = rng.choice(len(X), int(len(X) * 0.6), replace=False)
    return float(adjusted_rand_score(make().fit(X[first]).predict(X), make().fit(X[second]).predict(X)))


class ClusterModel:
    key = "model"

    def step(self, project):
        frame, _, X = prepared(project)
        rows = sample_rows(len(X))
        X = X[rows]
        top = max(2, min(project.values["kmax"], len(X) // 10))
        ks = list(range(2, top + 1))
        found = {name: {} for name in CLUSTERERS}
        for name in CLUSTERERS:
            for k in ks:
                labels = Grouper(name, k).fit(X).labels_
                if len(set(labels)) < 2:
                    continue
                found[name][k] = float(silhouette_score(X, labels))
        found = {name: scores for name, scores in found.items() if scores}
        best_k = {name: max(scores, key=scores.get) for name, scores in found.items()}
        best = {name: found[name][best_k[name]] for name in found}
        winner = max(best, key=best.get)
        recommended = "kmeans" if "kmeans" in best and best[winner] - best["kmeans"] <= 0.02 else winner
        steady = stability(lambda: Grouper(recommended, best_k[recommended]), X)

        project.values["scores"] = {name: [best[name], 0.0] for name in best}
        project.values["best_k"] = {name: int(k) for name, k in best_k.items()}
        top_score = best[recommended]
        findings = [f"{NAMES[name]}: best with {best_k[name]} groups, silhouette {best[name]:.3f}" for name in
                    sorted(best, key=best.get, reverse=True)]
        findings.append(f"Stability of {NAMES[recommended]} with {best_k[recommended]} groups: refitting on different parts of "
                        f"the data gives {steady:.0%} agreement on which rows belong together (1 = identical).")
        if top_score < 0.25:
            findings.append(f"WARNING: the best silhouette is only {top_score:.2f}. The data may have no clear groups, and any "
                            "grouping would be a convenient slicing rather than a discovery.")
        elif steady < 0.6:
            findings.append("WARNING: the groups change a lot when the data changes, so treat them as tentative.")
        why = (f"{NAMES['kmeans']} is within 0.02 of the best score and is the easiest to explain and reuse."
               if recommended == "kmeans" and winner != "kmeans"
               else f"{NAMES[recommended]} has the best silhouette score.")
        project.values["plots"] = {"model": lines(
            ks, [(NAMES[n], [found[n].get(k) for k in ks], "solid" if n == recommended else "dashed") for n in found],
            "Silhouette score by number of groups (higher is better)")}
        return Step(
            self.key, "Compare grouping methods",
            "Try several ways of grouping and several group counts, then choose.",
            findings,
            [Decision("algorithm", "Which method do you want to keep?", why,
                      options(*[(n, NAMES[n]) for n in sorted(best, key=best.get, reverse=True)]), recommended),
             Decision("k", "How many groups?",
                      f"{NAMES[recommended]} scores best with {best_k[recommended]}. Pick fewer if you could not act on that many; "
                      "scores usually fall slowly as groups are added, so a small loss for a simpler story is often worth it.",
                      options(*[(str(k), f"{k} groups") for k in ks]), str(best_k[recommended]))],
            "K-means places k centres and assigns each row to the nearest one. A Gaussian mixture lets groups be "
            "stretched and overlap softly. Hierarchical clustering repeatedly merges the two closest groups. "
            "None of them knows the right number of groups, so we compare scores for each.",
        )

    def apply(self, project, choices):
        name, k = choices["algorithm"], int(choices["k"])
        project.values.update(model=name, k=k)
        best = project.values["scores"]
        return Outcome(
            [f"Chosen: {NAMES[name]} with {k} groups.",
             "Silhouette of each method at its best: " + ", ".join(f"{NAMES[n]} {s[0]:.3f}" for n, s in best.items()) + "."],
            [Quiz("The best silhouette score is 0.12. What should you conclude?",
                  ["The groups are excellent", "The data has little real group structure", "The algorithm failed to run"], 1,
                  "Scores near zero mean groups overlap heavily. The grouping is a slicing of the data, not a finding.")],
            [("How did you choose the method and the number of groups?",
              "; ".join(f"{NAMES[n]} {s[0]:.3f}" for n, s in best.items())
              + f". Chose {NAMES[name]} with {k} groups, balancing silhouette score, stability and how many groups could be acted on.")],
        )


class AnomalyModel:
    key = "model"

    def step(self, project):
        frame, _, X = prepared(project)
        reference = project.values.get("reference")
        share = project.values["share"]
        rows = sample_rows(len(X))
        Xs = X[rows]
        truth = None
        if reference:
            counts = frame[reference].astype(str).value_counts()
            truth = (frame[reference].astype(str) == counts.index[-1]).to_numpy()[rows].astype(int)
        names = [n for n in DETECTORS if n != "lof" or len(Xs) >= 25]
        scores, flagged = {}, {}
        for name in names:
            detector = Detector(name, share).fit(Xs)
            scores[name] = detector.train_scores_
            flagged[name] = detector.train_scores_ > detector.threshold_

        results, findings = {}, []
        if truth is not None and truth.sum() > 0:
            for name in names:
                results[name] = float(average_precision_score(truth, scores[name]))
            findings.append(f"Average precision against '{reference}' (a detector never saw it; chance level is {truth.mean():.3f}):")
        else:
            for name in names:
                steady = []
                for seed in (1, 2, 3):
                    rng = np.random.default_rng(seed)
                    a, b = (rng.choice(len(Xs), int(len(Xs) * 0.7), replace=False) for _ in range(2))
                    first = Detector(name, share).fit(Xs[a]).predict(Xs)
                    second = Detector(name, share).fit(Xs[b]).predict(Xs)
                    union = np.sum((first == 1) | (second == 1))
                    steady.append(np.sum((first == 1) & (second == 1)) / union if union else 1.0)
                results[name] = float(np.mean(steady))
            findings.append("Stability: how much the flagged rows overlap when a detector is fitted on different parts of the data "
                            "(1 = the same rows every time). With no known examples there is no answer key, so this measures "
                            "consistency, not correctness.")
        for name in sorted(results, key=results.get, reverse=True):
            findings.append(f"{NAMES[name]}: {results[name]:.3f}")
        if len(names) > 1:
            overlaps = []
            for i, a in enumerate(names):
                for b in names[i + 1:]:
                    union = np.sum(flagged[a] | flagged[b])
                    overlaps.append(f"{NAMES[a]} and {NAMES[b]} flag the same rows {np.sum(flagged[a] & flagged[b]) / union:.0%} of the time"
                                    if union else "")
            findings.append("Agreement: " + "; ".join(o for o in overlaps if o) + ".")

        order = ("isolation_forest", "lof", "zscore")
        top = max(results.values())
        recommended = next(n for n in order if n in results and top - results[n] <= 0.02)
        project.values["scores"] = {n: [results[n], 0.0] for n in results}
        why = (f"{NAMES[recommended]} scores best" if results[recommended] == top
               else f"{NAMES[recommended]} is within 0.02 of the best score and is the more robust default")
        project.values["plots"] = {}
        return Step(
            self.key, "Compare detection methods",
            "Try several ways of scoring unusual rows and choose one.",
            findings,
            [Decision("algorithm", "Which detector do you want to keep?", why + ". The simple z-score rule is the baseline to beat.",
                      options(*[(n, NAMES[n]) for n in sorted(results, key=results.get, reverse=True)]), recommended)],
            "A z-score rule flags rows with a column far from its average: simple, but blind to unusual combinations. An "
            "isolation forest isolates rows with random cuts, and unusual rows need fewer cuts. Local outlier factor "
            "compares each row's neighbourhood density with its neighbours'.",
        )

    def apply(self, project, choices):
        name = choices["algorithm"]
        project.values["model"] = name
        scores = project.values["scores"]
        return Outcome(
            [f"Chosen: {NAMES[name]}.", "Scores: " + ", ".join(f"{NAMES[n]} {s[0]:.3f}" for n, s in scores.items()) + "."],
            [Quiz("Two detectors flag completely different rows and you have no known examples. What does that tell you?",
                  ["One of them is broken", "'Unusual' depends on the method, so look at the rows before trusting either",
                   "The data has no anomalies"], 1,
                  "Each method has its own idea of unusual. Without labels you must read the flagged rows yourself.")],
            [("Which detection methods did you try and why did you pick this one?",
              "; ".join(f"{NAMES[n]} {s[0]:.3f}" for n, s in scores.items()) + f". Chose {NAMES[name]}.")],
        )


class ReduceModel:
    key = "model"

    def step(self, project):
        frame, _, X = prepared(project)
        columns = X.shape[1]
        if columns < 2:
            raise ValueError("Reducing columns needs at least two input columns after preparation.")
        full = PCA(min(columns, len(X)), random_state=SEED).fit(X)
        cumulative = np.cumsum(full.explained_variance_ratio_)
        target = project.values["variance"]
        needed = int(np.searchsorted(cumulative, target) + 1)
        shown = list(range(1, min(columns, 10) + 1))
        recommended = min(needed, shown[-1])
        findings = [f"{columns} columns after preparation (categories become several columns).",
                    f"Components needed to keep {target:.0%}: {needed}.",
                    "Variation kept: " + ", ".join(f"{k} component{'s' if k > 1 else ''} {cumulative[k - 1]:.0%}" for k in shown[:6])]
        if needed >= columns * 0.8:
            findings.append("WARNING: almost every component is needed, so the columns are mostly independent and there is "
                            "little to simplify.")
        project.values["scores"] = {}
        project.values["plots"] = {"model": lines(
            list(range(1, len(cumulative[:12]) + 1)), [("Cumulative variation kept", cumulative[:12], "solid")],
            "Variation kept as components are added (higher is better)")}
        return Step(
            self.key, "Choose the number of components",
            "See how much each extra component adds, then decide where to stop.",
            findings,
            [Decision("components", "How many components do you want to keep?",
                      f"{recommended} is the smallest number that keeps {target:.0%}. Look for the point where adding more "
                      "components barely helps (the elbow).",
                      options(*[(str(k), f"{k} component{'s' if k > 1 else ''} ({cumulative[k - 1]:.0%})") for k in shown]),
                      str(recommended))],
            "PCA orders the new columns by how much variation they carry. The first captures the most, the second the most "
            "of what is left, and so on, each at a right angle to the last. Plotting the cumulative share shows where "
            "extra components stop being worth keeping.",
        )

    def apply(self, project, choices):
        n = int(choices["components"])
        project.values.update(model="pca", components=n)
        return Outcome(
            [f"Keeping {n} component{'s' if n > 1 else ''}."],
            [Quiz("The first two components keep 40% of the variation. What does that mean for a 2D plot of the data?",
                  ["The plot shows everything", "The plot shows only part of the structure, so groups may overlap that are apart in reality",
                   "The plot is wrong"], 1,
                  "A 2D picture is a shadow of the data. Always check how much variation it keeps.")],
            [("Why did you keep this many components?",
              f"{n}, to keep at least {project.values['variance']:.0%} of the variation while simplifying, judging by the cumulative variation curve.")],
        )


# ---------------------------------------------------------------------------------------------
# Stage 8: results
# ---------------------------------------------------------------------------------------------

def group_profiles(frame, labels, project):
    """One plain sentence per group: how it differs from everyone else."""
    config = project.values["config"]
    lines_ = []
    for group in sorted(set(labels)):
        inside = labels == group
        parts = []
        spread = []
        for column in (c for c in config["numeric"] if c in frame):
            values = pd.to_numeric(frame[column], errors="coerce")
            sd = values.std()
            if sd and np.isfinite(sd):
                spread.append((float((values[inside].mean() - values.mean()) / sd), column, values[inside].mean(), values.mean()))
        for difference, column, here, overall in sorted(spread, key=lambda t: -abs(t[0]))[:3]:
            if abs(difference) >= 0.3:
                parts.append(f"{column} {'higher' if difference > 0 else 'lower'} ({here:.4g} vs {overall:.4g} overall)")
        for column in (c for c in config["categorical"] if c in frame):
            shares = frame[column].astype(str)[inside].value_counts(normalize=True)
            overall = frame[column].astype(str).value_counts(normalize=True)
            value = shares.index[0]
            if shares.iloc[0] >= 0.5 and shares.iloc[0] >= 1.3 * overall[value]:
                parts.append(f"mostly {column} = {value} ({shares.iloc[0]:.0%} vs {overall[value]:.0%} overall)")
        lines_.append(f"Group {group + 1} ({inside.mean():.0%} of rows): " + ("; ".join(parts[:4]) or "close to the overall average"))
    return lines_


def separation(frame, labels, project):
    """How strongly each input column differs between groups, 0 (not at all) to 1."""
    config = project.values["config"]
    out = []
    for column in input_names(project, frame):
        if column in config["numeric"]:
            values = pd.to_numeric(frame[column], errors="coerce")
            ok = values.notna().to_numpy()
            if ok.sum() < 3 or not values[ok].var():
                continue
            overall = values[ok].mean()
            between = sum(((values[ok][labels[ok] == g].mean() - overall) ** 2) * (labels[ok] == g).sum() for g in set(labels[ok]))
            out.append([column, float(between / ((values[ok] - overall) ** 2).sum())])
        else:
            out.append([column, float(normalized_mutual_info_score(labels, frame[column].astype(str)))])
    return sorted(out, key=lambda item: -item[1])


class ClusterEvaluate:
    key = "evaluate"

    def step(self, project):
        return Step(
            self.key, "Check and describe the groups",
            "Fit the chosen grouping to all rows, test how solid it is, then describe each group in words.",
            [f"{NAMES[project.values['model']]} with {project.values['k']} groups will be fitted to every row.",
             "There is no test set, because nothing was predicted. Instead we check that the groups are clear, stable and "
             "describable."],
            [],
            "A group is only useful if you can say what makes it different. We list, for each group, the columns where it "
            "stands out. Naming the groups and deciding what to do about them is your job, not the algorithm's.",
        )

    def apply(self, project, choices):
        values = project.values
        frame, pre, X = prepared(project)
        name, k = values["model"], values["k"]
        pipeline = build_unsupervised("cluster", values["config"], name, k).fit(frame)
        labels = pipeline.named_steps["model"].labels_
        rows = sample_rows(len(X))
        metrics = {
            "silhouette": float(silhouette_score(X[rows], labels[rows])),
            "davies_bouldin": float(davies_bouldin_score(X, labels)),
            "calinski_harabasz": float(calinski_harabasz_score(X, labels)),
            "stability": stability(lambda: Grouper(name, k), X[rows]),
        }
        sizes = np.bincount(labels, minlength=k)
        profiles = group_profiles(frame, labels, project)
        names = [f"Group {g + 1}" for g in range(k)]
        notes = reference_notes(project, frame, labels, names)
        done = [f"Silhouette {metrics['silhouette']:.2f} (higher is better), Davies-Bouldin {metrics['davies_bouldin']:.2f} "
                f"(lower is better), stability {metrics['stability']:.2f}."]
        done += profiles + notes
        if sizes.min() < max(5, 0.02 * len(labels)):
            done.append(f"WARNING: the smallest group has only {sizes.min()} rows. It may be a handful of outliers, not a real group.")
        importance = separation(frame, labels, project)
        values.update(metrics=metrics, importance=importance, importance_label="What separates the groups (0 to 1)",
                      groups=profiles)
        values["plots"] = {**values.get("plots", {}), "evaluate": scatter(X, labels, names)}
        report.save_model(project, pipeline)
        save_results(project, frame, {"group": labels + 1})
        top = ", ".join(c for c, _ in importance[:3]) or "none clearly"
        interview = [("How good are your groups?", done[0] + " " + " ".join(profiles[:2])),
                     ("What separates the groups?",
                      f"{top}. Measured per column: for numbers, the share of its variation that lies between groups; "
                      "for categories, normalised mutual information with the group label.")]
        quiz = Quiz("A manager asks: 'Is Group 2 our loyal customers?' What can clustering tell you?",
                    ["It proved Group 2 is loyal", "Group 2 is similar on these columns; whether they behave differently must be tested",
                     "The algorithm names the groups itself"], 1,
                    "Clusters describe similarity on the columns you gave. Their meaning and usefulness are a human judgement to verify.")
        return Outcome(done, [quiz], interview)


class AnomalyEvaluate:
    key = "evaluate"

    def step(self, project):
        return Step(
            self.key, "Inspect the flagged rows",
            "Fit the chosen detector to every row, flag the most unusual and look at why.",
            [f"{NAMES[project.values['model']]} will flag the {project.values['share']:.0%} most unusual rows.",
             "Read the reasons. A detector can say that a row is unusual and roughly why; whether it matters is for a person."],
            [],
            "For each flagged row we show which columns are furthest from typical, so you can judge it quickly. If you gave a "
            "reference column, we also count how many of its marked rows were caught.",
        )

    def reasons(self, frame, project, rows):
        config = project.values["config"]
        out = {}
        stats = {}
        for column in (c for c in config["numeric"] if c in frame):
            values = pd.to_numeric(frame[column], errors="coerce")
            middle = values.median()
            spread = 1.4826 * (values - middle).abs().median() or values.std() or 1.0
            stats[column] = (values, middle, spread)
        for position in rows:
            parts = []
            candidates = sorted(((abs((v.iloc[position] - m) / s), c, v.iloc[position], m)
                                 for c, (v, m, s) in stats.items() if pd.notna(v.iloc[position])), reverse=True)
            for z, column, value, middle in candidates[:2]:
                if z >= 3:
                    parts.append(f"{column} = {value:.4g} (typical {middle:.4g})")
            for column in (c for c in config["categorical"] if c in frame):
                share = (frame[column].astype(str) == str(frame[column].iloc[position])).mean()
                if pd.notna(frame[column].iloc[position]) and share < 0.01:
                    parts.append(f"{column} = {frame[column].iloc[position]} (only {share:.1%} of rows)")
            out[position] = "; ".join(parts) or "an unusual combination of values"
        return out

    def apply(self, project, choices):
        values = project.values
        frame, pre, X = prepared(project)
        name, share = values["model"], values["share"]
        pipeline = build_unsupervised("anomaly", values["config"], name, share).fit(frame)
        detector = pipeline.named_steps["model"]
        scores = detector.train_scores_
        flagged = scores > detector.threshold_
        count = int(flagged.sum())
        metrics = {"flagged_share": count / len(frame)}
        done = [f"{count} of {len(frame)} rows flagged ({metrics['flagged_share']:.1%})."]
        reference = values.get("reference")
        if reference:
            counts = frame[reference].astype(str).value_counts()
            truth = (frame[reference].astype(str) == counts.index[-1]).to_numpy().astype(int)
            metrics.update(average_precision=float(average_precision_score(truth, scores)),
                           precision=float(precision_score(truth, flagged, zero_division=0)),
                           recall=float(recall_score(truth, flagged, zero_division=0)),
                           f1=float(f1_score(truth, flagged, zero_division=0)))
            done.append(f"Against '{reference}' ('{counts.index[-1]}' = {truth.sum()} rows): the detector caught "
                        f"{int((flagged & (truth == 1)).sum())} of them (recall {metrics['recall']:.0%}), and "
                        f"{metrics['precision']:.0%} of its flags were marked.")
        else:
            metrics["stability"] = values["scores"][name][0]
        order = np.argsort(-scores)[:min(count, 5)]
        why = self.reasons(frame, project, list(order))
        for position in order:
            done.append(f"Row {int(frame.index[position]) + 2} of your file (score {scores[position]:.2f}): {why[int(position)]}")
        z = pd.DataFrame({c: ((pd.to_numeric(frame[c], errors="coerce") - pd.to_numeric(frame[c], errors="coerce").median())
                              / (pd.to_numeric(frame[c], errors="coerce").std() or 1.0)).abs()
                          for c in values["config"]["numeric"] if c in frame})
        importance = sorted(([c, float(z[c][flagged].mean() - z[c][~flagged].mean())] for c in z.columns
                             if flagged.any() and (~flagged).any()), key=lambda item: -item[1])
        values.update(metrics=metrics, importance=[i for i in importance if np.isfinite(i[1])],
                      importance_label="How much more extreme flagged rows are, per column")
        values["plots"] = {**values.get("plots", {}), "evaluate": scatter(X, flagged.astype(int), ["Normal", "Unusual"])}
        report.save_model(project, pipeline)
        reasons = self.reasons(frame, project, list(np.where(flagged)[0]))
        save_results(project, frame, {
            "anomaly_score": np.round(scores, 4), "is_anomaly": flagged,
            "reason": [reasons.get(i, "") for i in range(len(frame))]})
        top = ", ".join(c for c, v in values["importance"][:3] if v > 0) or "no single column"
        interview = [("How did you find the unusual rows?",
                      f"{NAMES[name]} fitted on every row, flagging the most unusual {share:.0%}. " + done[0]),
                     ("How do you know the flagged rows are really problems?",
                      "I do not, from the data alone. 'Unusual' means different from most rows. Each flagged row needs a "
                      "person to check it; the reasons list which columns made it stand out. Main drivers: " + top + ".")]
        quiz = Quiz("You flag the top 2% most unusual rows, and 20 of 1,000 are flagged. Does that mean 2% of rows are bad?",
                    ["Yes", "No, the 2% was chosen by you, so it says nothing about how many are really bad",
                     "Yes, if the detector is accurate"], 1,
                    "The share is a setting, not a measurement. Whether any flagged row is a real problem needs checking.")
        return Outcome(done, [quiz], interview)


class ReduceEvaluate:
    key = "evaluate"

    def step(self, project):
        return Step(
            self.key, "Check and describe the components",
            "Fit PCA with the chosen size, measure what was kept and see what each component means.",
            [f"PCA with {project.values['components']} component(s) will be fitted to every row.",
             "A component is a blend of the original columns. The loadings below say which columns it is mostly made of."],
            [],
            "Reconstruction error measures what was thrown away: rebuild each row from its components and compare it with "
            "the original. Loadings show how much each original column contributes to a component.",
        )

    def apply(self, project, choices):
        values = project.values
        frame, pre, X = prepared(project)
        n = values["components"]
        pipeline = build_unsupervised("reduce", values["config"], "pca", n).fit(frame)
        pca = pipeline.named_steps["model"]
        Z = pca.transform(X)
        rebuilt = pca.inverse_transform(Z)
        names = [str(c).split("__", 1)[-1] for c in pipeline.named_steps["prepare"].get_feature_names_out()]
        kept = float(pca.explained_variance_ratio_.sum())
        metrics = {"explained_variance": kept, "reconstruction_error": float(((X - rebuilt) ** 2).mean()), "components": float(n)}
        done = [f"{n} component{'s' if n > 1 else ''} keep {kept:.0%} of the variation. Average squared reconstruction error per "
                f"value: {metrics['reconstruction_error']:.3f} (columns are scaled, so 1.0 would mean nothing was kept)."]
        for i in range(min(n, 3)):
            top = np.argsort(-np.abs(pca.components_[i]))[:3]
            blend = ", ".join(f"{'+' if pca.components_[i][j] > 0 else '-'}{names[j]}" for j in top)
            done.append(f"Component {i + 1} ({pca.explained_variance_ratio_[i]:.0%}): mostly {blend}")
        weight = (pca.components_ ** 2 * pca.explained_variance_ratio_[:, None]).sum(axis=0)
        importance = sorted(([names[j], float(weight[j])] for j in range(len(names))), key=lambda item: -item[1])[:10]
        reference = values.get("reference")
        if reference:
            labels_text = frame[reference].astype(str)
            groups = list(labels_text.value_counts().index[:8])
            code = labels_text.map({g: i for i, g in enumerate(groups)}).fillna(len(groups)).astype(int).to_numpy()
            plot = scatter(X, code, [*groups, "other"] if len(groups) < labels_text.nunique() else groups)
        else:
            plot = scatter(X, np.zeros(len(X), dtype=int), ["All rows"])
        values.update(metrics=metrics, importance=importance, importance_label="Which columns carry the most information")
        values["plots"] = {**values.get("plots", {}), "evaluate": plot}
        report.save_model(project, pipeline)
        save_results(project, frame, {f"component_{i + 1}": np.round(Z[:, i], 4) for i in range(n)})
        interview = [("What did dimensionality reduction give you?", done[0] + " " + " ".join(done[1:3])),
                     ("What do the components mean?",
                      "Each is a weighted blend of the original columns, chosen to capture as much variation as possible and to be "
                      "uncorrelated with the others. Their meaning is read from the loadings, and is a judgement.")]
        quiz = Quiz("Component 1 is mostly 'income' and 'spend'. Can you say 'component 1 is wealth'?",
                    ["Yes, PCA discovers real concepts", "It is a useful reading, but PCA only finds variation: the name is your interpretation",
                     "No, components have no meaning"], 1,
                    "PCA finds directions of variation. Naming them is interpretation, which may or may not match a real concept.")
        return Outcome(done, [quiz], interview)


class UnsupervisedRecommend:
    key = "recommend"

    def step(self, project):
        values = project.values
        goal = values["goal"]
        if goal == "cluster":
            findings = list(values.get("groups", []))
            action = "Name each group, then try something different for one group and compare with a group left alone."
        elif goal == "anomaly":
            findings = [f"{values['metrics']['flagged_share']:.1%} of rows flagged.",
                        "Strongest drivers: " + (", ".join(c for c, v in values["importance"][:3] if v > 0) or "no single column")]
            action = "Have a person review the flagged rows, and record which turn out to be real problems."
        else:
            findings = [f"{values['components']} components keep {values['metrics']['explained_variance']:.0%} of the variation.",
                        "Columns carrying the most information: " + ", ".join(c for c, _ in values["importance"][:3])]
            action = "Use the components for plotting or as inputs to another model, and compare results with and without."
        findings.append(f"Suggested next step: {action}")
        return Step(
            self.key, "Explain and recommend",
            "Turn the result into something a decision-maker can act on.",
            findings,
            [Decision("verdict", "What would you recommend?",
                      "Results with no answer key need real-world testing before anyone relies on them.",
                      options(*VERDICTS.items()), "trial")],
            "An unsupervised result is a suggestion, not a fact. Test it: act on a group, review a flag, or compare a model "
            "with and without the new columns, and see whether the result holds.",
        )

    def apply(self, project, choices):
        values = project.values
        values["verdict"] = choices["verdict"]
        goal = values["goal"]
        limits = {
            "cluster": "groups depend on the columns and scaling chosen, and have no ground truth",
            "anomaly": "unusual is not the same as wrong, and the flagged share is a setting",
            "reduce": "components are blends whose meaning is interpretation, and some variation is discarded",
        }[goal]
        outcome = Outcome(
            ["Written: report.docx, interview_notes.docx, results.csv and a script that refits your model.",
             f"Your recommendation: {VERDICTS[choices['verdict']]}."],
            [Quiz("Your analysis found three customer groups. What is the best evidence that they are useful?",
                  ["The silhouette score is high", "Treating the groups differently improves an outcome you can measure",
                   "The algorithm converged"], 1,
                  "A statistical score shows structure. Usefulness is shown by an experiment that changes an outcome.")],
            [("What did you recommend and what are the limits?",
              f"Recommendation: {choices['verdict']}. Limits: {limits}; one dataset; and the result needs testing in the real world.")],
        )
        report.export(project, outcome)
        return outcome
