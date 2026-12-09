"""
The teaching layer: a short spoken-style lesson for each stage, plain-language hints for each
choice, and a guessing game where the data allows one.

Everything here is added around the stages (see Project.current_step), so the stages only
decide and compute. Lessons use the learner's own problem, column names and numbers, so
the examples are about their project, not a generic one.
"""

TERMS = {
    "target": "The column you want to predict: the answer you will know later but want to guess earlier.",
    "feature": "One input column, a clue the model may use to guess the target.",
    "positive class": "The outcome you most want to find, for example the customers who leave.",
    "precision": "Of the cases the model flagged, the share that were really positive. High precision means few false alarms.",
    "recall": "Of all the real positive cases, the share the model found. High recall means few missed cases.",
    "MAE": "Mean absolute error: on average, how far off the predictions are, in the target's own units.",
    "RMSE": "Like MAE, but big misses count much more. Use it when one large error is far worse than several small ones.",
    "duplicate": "A row that appears more than once, identical in every column.",
    "missing value": "An empty cell. The model cannot use it until it is filled in or marked.",
    "data leakage": "When the model sees something during learning that it would not have in real life, so scores look great and then fail.",
    "test set": "Rows locked away until the end, used once to give an honest score.",
    "cross-validation": "Splitting the training rows into 5 parts and rotating which part acts as the practice exam.",
    "median": "The middle value when sorted. Unlike the average, a few extreme values do not pull it around.",
    "one-hot encoding": "Turning a text category into one yes/no column per value, so a model can use it.",
    "baseline": "A deliberately simple guess that ignores the inputs. Any real model has to beat it.",
    "overfitting": "Memorising the practice data, noise and all, so new data is handled badly.",
    "threshold": "The probability above which a case is flagged. Lower finds more cases but raises more false alarms.",
    "correlation": "Two things moving together. It does not mean one causes the other.",
}


def slide(title, text, example="", terms=()):
    return {"title": title, "text": text, "example": example, "terms": [[t, TERMS[t]] for t in terms]}


def facts(project):
    """The learner's own numbers, used to make the lessons about their project."""
    values = project.values
    problem = project.state.get("problem") or "answer your question with data"
    return {
        "problem": problem.rstrip(". "),
        "rows": len(project.data),
        "cols": len(project.data.columns),
        "target": values.get("target") or "the target",
        "values": values,
    }


def rare_share(project):
    """(rarer value, its share in percent, commoner value, its share) for a two-valued target, else None."""
    target = project.values.get("target")
    if target not in project.data:
        return None
    shares = project.data[target].dropna().astype(str).value_counts(normalize=True)
    if len(shares) != 2:
        return None
    return shares.index[1], round(shares.iloc[1] * 100), shares.index[0], round(shares.iloc[0] * 100)


def lesson(key, project):
    goal = project.values.get("goal", "predict")
    if goal != "predict":
        custom = lessons_goals.lesson(goal, key, project)
        if custom:
            return custom
    return [*lesson_for_prediction(key, project), *lessons_goals.lesson_extra(project, key)]


def lesson_for_prediction(key, project):
    f = facts(project)
    t = f["target"]
    rare = rare_share(project)
    binary = project.values.get("task") == "binary" or rare is not None

    if key == "problem":
        return [
            slide("Start with a question, not an algorithm",
                  f"Every data science project begins with a question someone cares about. Yours: “{f['problem']}”. "
                  f"The file you uploaded, with {f['rows']:,} rows, is the evidence we will use to answer it.",
                  "A doctor does not start by choosing a machine. First comes the question: what do we want to know about "
                  "this patient? The tests come after.", ()),
            slide("The target is the answer you want",
                  f"The target is the single column you want to predict. The other {f['cols'] - 1} columns become clues, called "
                  "features. Choosing the target is choosing what the whole project is about.",
                  "Predicting house prices: the price is the target. Size, area and age of the house are the clues.",
                  ("target", "feature")),
            slide("Would you have the clues in time?",
                  "A clue is only useful if you would know it at the moment you need the prediction. If a column is filled "
                  "in after the outcome happens, it is cheating, and we will meet that problem again in the data stage.",
                  "Guessing tomorrow's weather by reading tomorrow's newspaper is not forecasting.", ("data leakage",)),
            slide("Not every question has an answer column",
                  "Predicting needs a column of known answers. Forecasting predicts a number over time. But sometimes you have "
                  "no answers at all, and want to find groups, spot unusual rows, or simplify many columns into a few. Choose "
                  "the goal that matches your question, and PrismPath changes the stages to fit.",
                  "‘Which customers will leave?’ needs past answers. ‘What kinds of customer do we have?’ does not.",
                  ()),
        ]

    if key == "task":
        slides = [
            slide("What kind of answer are you after?",
                  "The kind of answer decides the kind of model and how we measure success. A yes/no answer is called "
                  "binary classification, one of several categories is multi-class, and a number is regression.",
                  "“Will it rain?” is yes/no. “Which kind of weather?” is a category. “How many millimetres?” is a number."),
        ]
        if rare:
            slides.append(slide(
                "Why accuracy can fool you",
                f"In your data {rare[3]}% of rows are ‘{rare[2]}’ and {rare[1]}% are ‘{rare[0]}’. A lazy model that always "
                f"says ‘{rare[2]}’ would be right {rare[3]}% of the time and find none of the ‘{rare[0]}’ cases. "
                "That is why we look at precision and recall, not just accuracy.",
                "A smoke alarm that never rings is correct on 99.9% of days, and useless on the one day that matters.",
                ("precision", "recall")))
            slides.append(slide(
                "Which mistake costs more?",
                f"A model makes two kinds of mistake: it raises a false alarm, or it misses a real ‘{rare[0]}’. "
                "Only you know which is worse in your situation, and your answer steers the whole project.",
                "Smoke alarm: a false alarm is annoying, a missed fire is a disaster. A spam filter is the opposite: "
                "losing a real email hurts more than letting one spam through.", ("positive class",)))
        else:
            slides.append(slide(
                "Choosing how errors are counted",
                f"For a number like ‘{t}’ you pick a ruler. MAE says every unit of error counts the same. RMSE punishes "
                "big misses much harder. Pick RMSE when one large miss is far worse than several small ones.",
                "A delivery estimate that is 5 minutes late five times is fine. One that is 2 hours late once ruins a day.",
                ("MAE", "RMSE")))
        return slides

    if key == "data":
        return [
            slide("Look before you trust",
                  f"Real data is messy: typos, gaps, repeats, odd codes. Before any model sees these {f['rows']:,} rows we "
                  "check them, because a model learns whatever it is given, mistakes included.",
                  "A restaurant inspector checks the kitchen before anyone tastes the food."),
            slide("Repeats and look-alikes",
                  "Exact duplicates can land in both the practice data and the test, so the model seems clever when it "
                  "is only remembering. Different spellings of one category (‘Yearly’, ‘yearly’) split a group into "
                  "pieces too small to learn from.",
                  "If last year's exam questions reappear on this year's paper, the score tells you nothing.",
                  ("duplicate",)),
            slide("Codes that pretend to be numbers",
                  "Some datasets write 9999 or -1 to mean ‘unknown’. Read as real numbers they distort every average. "
                  "We flag them so you can treat them as missing, ideally after asking whoever owns the data.",
                  "A form where people who skip the age box get recorded as 999 years old.", ("missing value",)),
        ]

    if key == "split":
        return [
            slide("Seal the exam paper",
                  f"We will lock some of your {f['rows']:,} rows away now, before the model learns anything. They are the final exam: "
                  "the one fair way to find out how the model copes with cases it has never seen.",
                  "A teacher does not teach from the final exam questions.", ("test set",)),
            slide("Why do it first",
                  "Anything computed from the whole dataset, even an average, lets a little knowledge of the test rows "
                  "leak into training. Splitting first closes that door.",
                  "If you peek at the exam answers while studying, your result proves nothing.", ("data leakage",)),
            slide("Practice exams inside the training data",
                  "While we build, we cannot touch the sealed exam. Instead we rotate: learn on 4 fifths of the training "
                  "rows, score on the fifth that was held back, and repeat five times.",
                  "Practice papers before the real exam: you can take as many as you like.", ("cross-validation",)),
        ]

    if key == "prepare":
        return [
            slide("Models are fussy eaters",
                  "Most models want numbers only, no empty cells, and nothing that identifies a row. Preparing the data "
                  "means handing them exactly that.",
                  "A chef washes, peels and chops before cooking. Nobody throws whole vegetables in the pot."),
            slide("Filling the gaps sensibly",
                  "Empty numbers are filled with the median, the typical value, which extreme values cannot drag around. "
                  "Empty text is marked ‘(missing)’, because being missing can itself be a clue.",
                  "Salaries in a team with one CEO: the average looks rich, the median describes the typical person.",
                  ("median", "missing value")),
            slide("Learn only from the training rows",
                  "Every number used to fill a gap or rescale a column is calculated from the training rows alone, then "
                  "reused as it is on new data. Text categories become yes/no columns.",
                  "You fill in a class register using this class's notes, not next year's.", ("one-hot encoding",)),
        ]

    if key == "features":
        return [
            slide("Give the model better clues",
                  "A feature is a column the model can use. Often the best ones are not in the file as they are, "
                  "but made by combining columns using what you know about the subject.",
                  "‘Price’ and ‘area’ are useful. ‘Price per square metre’ is what buyers actually compare.",
                  ("feature",)),
            slide("We test every idea",
                  "PrismPath tries simple ratios between your number columns and measures whether each helps, using the "
                  "practice exams. Only a clear gain is recommended: a tiny gain is usually luck.",
                  "A coach tries a new drill for several sessions and keeps it only if results clearly improve."),
            slide("More clues is not always better",
                  "Useless features add noise the model can mistake for a pattern. Fewer, meaningful features usually "
                  "generalise better.",
                  "A witness who mentions every detail, relevant or not, makes it harder to find the truth.",
                  ("overfitting",)),
        ]

    if key == "model":
        return [
            slide("Start with a baseline",
                  "First we measure a deliberately dumb guess that ignores your inputs. It is the score to beat. "
                  "If a clever model cannot beat it, your data may not contain what you hoped.",
                  "Before hiring a coach, see how you run with no training at all.", ("baseline",)),
            slide("Three styles of model",
                  "A linear model adds up weighted clues, like a scorecard. A random forest asks many decision trees and "
                  "takes a vote. Gradient boosting builds trees one after another, each fixing the last one's mistakes.",
                  "Scorecard: points for each factor. Forest: a panel of judges voting. Boosting: a team where every new "
                  "member studies the previous members' errors."),
            slide("A fair race, and why simple can win",
                  "Every model is scored with the same practice exams on the same rows. The most complex one is not "
                  "automatically best: it can memorise noise.",
                  "A student who memorises last year's answers does well on practice and badly on new questions.",
                  ("overfitting", "cross-validation")),
        ]

    if key == "evaluate":
        looks = project.state.get("test_looks", 0)
        slides = [
            slide("Open the sealed exam, once",
                  "Now the test rows are used for the first time. The score is honest only if we do not tune the model "
                  "afterwards and look again."
                  + (f" This test set has already been used {looks} time(s), so treat the score with caution." if looks else ""),
                  "A mock exam you may retake as often as you like. The real exam counts once.", ("test set",)),
            slide("Read the mistakes, not just the score",
                  "A single number hides the story. We also show how many cases were found and how many alarms were false, "
                  "and which inputs the model relied on most.",
                  "A student's mark says little. Which topics they got wrong tells you what to do next."),
        ]
        if binary:
            slides.append(slide(
                "How sure before we act?",
                "The model gives each case a probability. The threshold is the line above which we flag it. Lower finds "
                "more real cases and raises more false alarms. You choose using what you said about which mistake costs more.",
                "A doctor orders more tests when the risk is above 10%, not only above 90%, because missing the illness costs more.",
                ("threshold", "precision", "recall")))
        return slides

    if key == "recommend":
        return [
            slide("From numbers to a decision",
                  "A model is only useful if it changes what someone does. We turn the results into a recommendation: "
                  "use it now, try it on a small group first, or collect better data.",
                  "A forecast says 70% chance of rain. You still decide whether to carry an umbrella."),
            slide("Patterns are not causes",
                  "If a clue ranks high, it goes together with the outcome. It does not prove it causes it. Only an "
                  "experiment, such as a trial with a comparison group, can show that acting on it helps.",
                  "Ice cream sales and sunburn rise together. Banning ice cream would not stop sunburn: the sun does both.",
                  ("correlation",)),
            slide("Say the limits out loud",
                  "In an interview, the strongest answers name the limits: one dataset, a random split, light tuning. "
                  "Saying what you did not do shows you understand what you did.",
                  "A good scientist ends a report with ‘what we could not conclude’."),
        ]
    return []


def guess(key, project):
    """A question to answer before the page reveals the real number, or None."""
    if key == "task":
        rare = rare_share(project)
        if rare:
            return {
                "question": f"Out of every 100 rows, how many do you think are ‘{rare[0]}’?",
                "answer": rare[1],
                "unit": "out of 100",
                "reveal": f"In your data it is {rare[1]} out of 100. "
                          "When one outcome is this much rarer, a model can look accurate while missing it entirely.",
            }
    return None


# What each choice means in real life, shown when the learner selects it. ("*" matches any value.)
HINTS = {
    ("target", "*"): "The answer the model will learn to predict. Everything else becomes a clue.",
    ("task", "binary"): "Two possible outcomes, like yes/no. The model gives each case a probability.",
    ("task", "multiclass"): "One of several categories. Every category matters, including rare ones.",
    ("task", "regression"): "A number, such as a price. The model's error is measured in the same units.",
    ("positive", "*"): "This is the case you most want to find. Recall and precision will be about this group.",
    ("cost", "miss"): "You would rather raise extra alarms than let a real case slip by. Expect the model to flag more cases.",
    ("cost", "false_alarm"): "Each alarm is expensive, so you want flagged cases to be right. Expect the model to flag fewer cases.",
    ("cost", "equal"): "Both mistakes hurt about the same, so the model aims for a balance.",
    ("error", "mae"): "Easy to explain: on average, predictions are off by this much.",
    ("error", "rmse"): "Big misses count much more. Choose this if one large error is far worse than several small ones.",
    ("duplicates", "drop"): "Each repeated row is kept once, so the model cannot memorise it. Safe unless repeats are real separate events.",
    ("duplicates", "keep"): "Use this only if each repeat is a genuine, separate event, such as two real purchases.",
    ("merge_spellings", "*"): "Spellings that differ only in capitals or spaces are treated as one category.",
    ("placeholders", "*"): "The odd code is treated as an empty cell and filled in like other gaps.",
    ("method", "file"): "Uses the split your file already has, so your score can be compared with others who used it.",
    ("method", "random"): "Shuffles the rows and sets some aside. Fine when row order carries no meaning.",
    ("test_size", "0.15"): "More rows to learn from, but a less reliable final score.",
    ("test_size", "0.2"): "A common balance: enough rows to judge fairly and most to learn from.",
    ("test_size", "0.3"): "A more reliable final score, with fewer rows left to learn from.",
    ("drop", "*"): "Leaving a column out means the model never sees it. Drop IDs, and anything you would not know at prediction time.",
    ("numeric_impute", "median"): "Fills a gap with the typical value. A few extreme values do not distort it.",
    ("numeric_impute", "mean"): "Fills a gap with the average. Simple, but extreme values pull it around.",
    ("categorical_impute", "label_missing"): "Adds a ‘(missing)’ category, keeping the fact that the value was missing.",
    ("categorical_impute", "most_frequent"): "Fills a gap with the commonest value, as if the answer were the usual one.",
    ("ratios", "*"): "A new column made by dividing one column by another, so the model can see the relationship directly.",
    ("model", "linear"): "A scorecard: simple, fast, and easy to explain in an interview.",
    ("model", "random_forest"): "Many decision trees voting. Handles curved and mixed patterns, harder to explain.",
    ("model", "gradient_boosting"): "Trees built one after another, each fixing the last one's mistakes. Often the most accurate, easiest to overfit.",
    ("threshold", "*"): "Cases scoring above this probability are flagged. Lower means more cases found and more false alarms.",
    ("verdict", "use"): "Choose this only if the test results are strong and the cost of mistakes is acceptable.",
    ("verdict", "trial"): "Try it on a small group with a comparison group, then measure whether acting on it really helps.",
    ("verdict", "improve"): "The model is not good enough yet. Better or more data will help more than a fancier model.",
}


def hint(decision_key, value):
    return HINTS.get((decision_key, value)) or HINTS.get((decision_key, "*"), "")


# ---------------------------------------------------------------------------------------------
# Second layer of teaching: simpler wording, real-world stories, live demos and mistake coaching.
# ---------------------------------------------------------------------------------------------

VERSION = 3  # bump when the teaching content changes shape, so saved steps pick it up

# The same slides in one or two very plain sentences (shown by "I didn't get it" and in beginner mode).
SIMPLE = {
    "Start with a question, not an algorithm": "Before touching any tools, decide what you want to find out. The data is only the evidence.",
    "The target is the answer you want": "Pick the one thing you want to guess. Every other column is a hint.",
    "Would you have the clues in time?": "Only use hints you would really have when you need to guess. No peeking at the future.",
    "What kind of answer are you after?": "Is the answer yes or no, a pick from a list, or a number? That choice decides how we score the model.",
    "Why accuracy can fool you": "If almost everyone stays, saying ‘everyone stays’ sounds great but finds nobody who leaves. So we also count how many real cases we catch.",
    "Which mistake costs more?": "A model can be wrong in two ways. Decide which one would hurt you more.",
    "Choosing how errors are counted": "Decide how much one big mistake should matter compared with several small ones.",
    "Look before you trust": "Check the data for mess first. Messy data gives wrong answers.",
    "Repeats and look-alikes": "Copies and spelling differences confuse the model, so we find them and fix them.",
    "Codes that pretend to be numbers": "Sometimes 9999 secretly means ‘we don't know’. We tell the model so.",
    "Seal the exam paper": "Hide some rows now. At the end they give the model a fair test.",
    "Why do it first": "If the model sees the test rows early, it is like seeing the exam before sitting it.",
    "Practice exams inside the training data": "Inside the study rows we take turns hiding a part, as a practice test.",
    "Models are fussy eaters": "Models only understand tidy numbers, so we clean the data into that shape.",
    "Filling the gaps sensibly": "Blank cells get a sensible fill so the model can still use that row.",
    "Learn only from the training rows": "Work out every fix from the study rows only, never from the hidden test rows.",
    "Give the model better clues": "Sometimes combining two columns gives a much clearer hint than either alone.",
    "We test every idea": "We try each new clue and keep it only if it clearly helps.",
    "More clues is not always better": "Too many weak clues just add noise.",
    "Start with a baseline": "First see how well a lazy guess does. A real model has to beat it.",
    "Three styles of model": "Three ways to learn: add up points, take a vote, or learn from earlier mistakes step by step.",
    "A fair race, and why simple can win": "All models take the same practice tests. The fanciest one does not always win.",
    "Open the sealed exam, once": "Now we use the hidden rows, one time only, for an honest score.",
    "Read the mistakes, not just the score": "Look at what kind of mistakes the model makes, not only its mark.",
    "How sure before we act?": "Choose how confident the model must be before it raises a flag.",
    "From numbers to a decision": "A score only matters if it leads to a decision.",
    "Patterns are not causes": "Two things moving together does not mean one makes the other happen.",
    "Say the limits out loud": "Be honest about what you did not do. It shows you understand what you did.",
    "Not every question has an answer column": "Sometimes there are no answers to learn from. Then you can find groups, odd rows or a simpler view.",
}

_plain = slide


def slide(title, text, example="", terms=()):  # noqa: F811 (adds the simpler version to every slide)
    return {**_plain(title, text, example, terms), "simple": SIMPLE.get(title, "")}


# A real case for each stage. Told briefly and without figures that are easy to misremember.
STORIES = {
    "problem": {
        "title": "Amazon's hiring tool",
        "what": "Around 2014 Amazon engineers built an experimental tool to rate job candidates, trained on ten years of past "
                "hiring. Reuters reported in 2018 that it had learned to mark down CVs mentioning women's activities, because "
                "most earlier hires were men. The team gave up on it.",
        "lesson": "The data answered ‘who did we hire before?’, not ‘who will do the job well?’. "
                  "Get the question right before you touch a model.",
        "source": "Reuters, 2018",
    },
    "task": {
        "title": "Zillow and the cost of being wrong",
        "what": "Zillow bought homes using its price-prediction models. In 2021 it shut the business down after large losses. "
                "Reports at the time pointed to forecasting errors in a fast-moving market: paying too much for a house hurts "
                "far more than missing a bargain.",
        "lesson": "A model can be ‘fairly accurate’ and still lose money when one kind of mistake is much more "
                  "expensive. Decide which mistake costs more before you choose a score.",
        "source": "Zillow announcement and press coverage, 2021",
    },
    "data": {
        "title": "The Mars Climate Orbiter",
        "what": "In 1999 NASA lost a Mars spacecraft because one team's software reported thrust in pound-force seconds while "
                "another team's software expected newtons. Every number looked fine on its own.",
        "lesson": "Know what every column means and what unit it is in. Clean-looking numbers can still mean the wrong thing.",
        "source": "NASA investigation board, 1999",
    },
    "split": {
        "title": "Test images hiding in the training set",
        "what": "In 2019 researchers checked the popular CIFAR-10 image benchmark and found that a few percent of its test "
                "images had near-duplicates in the training set. Models were being partly graded on images they had effectively seen.",
        "lesson": "Remove duplicates and split before learning anything. A test only counts if the model has not seen it.",
        "source": "Barz and Denzler, 2019",
    },
    "prepare": {
        "title": "Excel turns genes into dates",
        "what": "A 2016 study found that Excel had silently turned gene names such as SEPT2 into dates in the supplementary "
                "gene lists of roughly one in five genetics papers it checked.",
        "lesson": "Tools can change your data without telling you. Look at the data again after every preparation step.",
        "source": "Ziemann, Eren and El-Osta, Genome Biology, 2016",
    },
    "features": {
        "title": "X-ray models that learned the hospital",
        "what": "In 2018 researchers found that pneumonia-spotting models trained on chest X-rays partly relied on cues that "
                "revealed which hospital an image came from, because pneumonia was more common at some hospitals. Performance "
                "dropped at hospitals the model had not seen.",
        "lesson": "A model uses any clue that predicts the answer in your data, even one that means nothing in real life. "
                  "Check what it relies on.",
        "source": "Zech et al., PLOS Medicine, 2018",
    },
    "model": {
        "title": "The Netflix Prize winner nobody deployed",
        "what": "Netflix paid a million dollars for a recommendation model that beat its own by about ten percent. It later "
                "wrote that the winning blend of many models was not worth the engineering effort to run, and used only part of it.",
        "lesson": "Complexity has a cost. Compare against a simple baseline, then ask whether the extra gain is worth it.",
        "source": "Netflix Tech Blog, 2012",
    },
    "evaluate": {
        "title": "A hospital alert that did not travel",
        "what": "A 2021 study tested a widely used sepsis alert on patients at one hospital system and found that it missed "
                "many cases and raised many alerts, performing worse than its developer had reported.",
        "lesson": "A score from the builder's own data may not hold on new data. Test honestly, once, and read the mistakes.",
        "source": "Wong et al., JAMA Internal Medicine, 2021",
    },
    "recommend": {
        "title": "Google Flu Trends",
        "what": "Google estimated flu levels from search terms and was celebrated in 2009. A few years later it was "
                "overestimating flu badly, partly because search behaviour changed. Google later retired it.",
        "lesson": "A pattern is not a mechanism. Say what the model found, what it cannot prove, and test before acting on it.",
        "source": "Lazer et al., Science, 2014",
    },
}


def story(key, project=None):
    goal = project.values.get("goal", "predict") if project is not None else "predict"
    return lessons_goals.STORIES.get((goal, key)) or STORIES.get(key)


def demo(key, project):
    """Data for a live demo on this stage, or None."""
    values = project.values
    if key == "split" and values.get("goal", "predict") == "predict":
        target = values.get("target")
        rows = int(project.data[target].notna().sum()) if target in project.data else len(project.data)
        return {"kind": "folds", "rows": rows}
    if key == "evaluate" and values.get("curve"):
        curve = values["curve"]
        first = curve[0]
        return {"kind": "threshold", "points": curve, "positives": first["tp"] + first["fn"],
                "total": first["tp"] + first["fp"] + first["fn"] + first["tn"]}
    return None


# For each quiz: why each wrong option is tempting (one entry per option, "" for the right one),
# and a similar question to try again. Looked up by the start of the question.
COACHING = [
    ("What should you settle before choosing any algorithm?", {
        "traps": ["Tools feel like the real work, so people start there. But the fastest library cannot tell you whether you are solving the right problem.", "",
                  "Settings such as tree count are tuning details. Tuning a model for the wrong question wastes effort."],
        "again": {"question": "A manager says ‘build me a model with our data’. What do you ask first?",
                  "options": ["What decision will this help someone make?", "Which algorithm they prefer", "How big the server is"],
                  "answer": 0, "explanation": "The decision a model supports decides the data, the score and what ‘good enough’ means."}}),
    ("95% of customers stay.", {
        "traps": ["", "This flips the numbers. Saying ‘stays’ for everyone is right for every stayer, so accuracy is high, not low. It just never finds a leaver.",
                  "It looks like a compromise, but a model that says the same thing every time cannot catch half of anything."],
        "again": {"question": "A test for a rare illness (1 in 100 people have it) always says ‘healthy’. What accuracy does it score?",
                  "options": ["99%", "1%", "50%"], "answer": 0,
                  "explanation": "Right for 99 people, wrong for the 1 who matters. Accuracy hides that."}}),
    ("Why use macro F1", {
        "traps": ["Metrics do not change training speed. They only change how we score.", "",
                  "Macro F1 is often lower than accuracy, because rare classes pull it down. That is exactly its job: it exposes them."],
        "again": {"question": "A model scores 90% accuracy but never predicts the smallest category. Which score would reveal this?",
                  "options": ["Accuracy", "Macro F1", "Neither"], "answer": 1,
                  "explanation": "Macro F1 gives the missed category the same weight as the biggest one."}}),
    ("Which metric punishes one very large error", {
        "traps": ["MAE adds errors up as they are, so one huge miss counts the same as one small miss.", "",
                  "They only agree when every error is the same size."],
        "again": {"question": "Delivery times are off by 1, 1, 1 and 9 minutes. Which score is more alarmed by the 9?",
                  "options": ["MAE", "RMSE", "The same"], "answer": 1,
                  "explanation": "RMSE squares each error first, so 9 counts as 81 while 1 counts as 1."}}),
    ("A column is filled in only AFTER", {
        "traps": ["It is predictive, but only because it is a consequence of the answer. Predictive and usable are different things.", "",
                  "Then the test score would mean nothing. The model must have the same kind of information in training, testing and real life."],
        "again": {"question": "A model must predict readmission at admission time, but uses ‘discharge medication’, recorded at discharge. Is that a problem?",
                  "options": ["No, it helps accuracy", "Yes, it is not known when the prediction is needed", "Only if it has gaps"],
                  "answer": 1, "explanation": "Information from the future is leakage: great scores now, useless in practice."}}),
    ("Why split BEFORE filling missing values", {
        "traps": ["", "The order does not change speed. It changes honesty.",
                  "Scaling works with any number of rows. What matters is which rows it learns from."],
        "again": {"question": "You fill gaps with the average of ALL rows, then split. What went wrong?",
                  "options": ["Nothing", "Test rows helped decide the average", "The average is the wrong measure"], "answer": 1,
                  "explanation": "Even a single average carries a little knowledge of the test rows into training."}}),
    ("Why drop a customer ID column?", {
        "traps": ["Size is not the issue. Usefulness is.", "",
                  "It can be encoded, and that is the danger: one column per customer, and the model memorises them."],
        "again": {"question": "A column ‘row number’ runs from 1 to 3000. Should the model use it?",
                  "options": ["Yes, more information is better", "No, it says nothing about a new case", "Only for text models"], "answer": 1,
                  "explanation": "A row number describes where the row sits in the file, not anything about the case."}}),
    ("A new feature raises the score by 0.001", {
        "traps": ["The number is higher, but scores wobble by 0.03 between folds by chance alone.", "",
                  "Leakage usually shows as a suspiciously large jump, not a tiny one."],
        "again": {"question": "A model scores 0.80, 0.82 and 0.78 on three folds. A tweak scores 0.801. What do you conclude?",
                  "options": ["It is better", "We cannot tell it from chance", "It is worse"], "answer": 1,
                  "explanation": "A change far smaller than the natural wobble cannot be told apart from luck."}}),
    ("Why compare against a baseline?", {
        "traps": ["", "A baseline is one more thing to compute. It never speeds anything up.",
                  "No library forces it. It is a habit of careful people."],
        "again": {"question": "Your model scores 80%. Always guessing the common answer scores 82%. Is the model good?",
                  "options": ["Yes, 80% is high", "No, it is worse than guessing", "They cannot be compared"], "answer": 1,
                  "explanation": "A score means little until you know what doing nothing clever would score."}}),
    ("The model flagged", {
        "traps": ["Recall divides by ALL real cases, including the ones the model missed. Here we divided by the flagged cases.", "",
                  "Accuracy also counts the correct passes. This ratio only looks at what was flagged."],
        "again": {"question": "A model finds 40 of the 100 real cases. What is 40/100?",
                  "options": ["Precision", "Recall", "Accuracy"], "answer": 1,
                  "explanation": "Recall divides by all real cases: how many of them did we find?"}}),
    ("Cross-validation was much better than the test score", {
        "traps": ["", "If the test were easier, its score would be higher, not lower.",
                  "A broken metric would distort both scores in the same way."],
        "again": {"question": "You tried 50 settings and kept the best cross-validation score. The test score is lower. Why?",
                  "options": ["The best of 50 is partly luck", "Test sets are always lower", "Cross-validation is wrong"], "answer": 0,
                  "explanation": "Picking the winner of many tries picks some luck along with it."}}),
    ("The model shows customers with many support calls", {
        "traps": ["The two do appear together, which makes causation tempting. But a faulty service could cause both.", "",
                  "That is a claim about making something happen. The data only shows things moving together."],
        "again": {"question": "Cities with more ice-cream sales have more drownings. What can you safely say?",
                  "options": ["Ice cream causes drowning", "They rise together, and summer drives both", "Ban ice cream"], "answer": 1,
                  "explanation": "A third factor, hot weather, explains both."}}),
]


def coach_quiz(quiz):
    """The quiz with 'traps' and 'again' added when we have coaching for that question."""
    for start, extra in COACHING:
        if quiz["question"].startswith(start):
            return {**quiz, **extra}
    return quiz


# Teaching for the goals beyond ordinary prediction. Imported last because it adds to the tables above.
from mlos.guided import lessons_goals  # noqa: E402
