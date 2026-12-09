"""
Teaching content for the goals beyond ordinary prediction: finding groups, spotting unusual
rows, simplifying columns and forecasting. It plugs into lessons.py, which calls `lesson` and
`STORIES` for any project whose goal is not 'predict', and merges the hints, terms and quiz
coaching defined here into its own tables.
"""

from mlos.guided import lessons
from mlos.guided.pipeline import NONE

lessons.TERMS.update({
    "clustering": "Sorting rows into groups of look-alikes, without being told what the groups are.",
    "silhouette score": "For each row, how much closer it is to its own group than to the next nearest one. 1 is perfect; near 0 means groups overlap.",
    "scaling": "Rewriting every number column onto a common scale, so a column measured in thousands does not outvote one measured in single digits.",
    "anomaly": "A row that differs from most of the others. Unusual does not mean wrong.",
    "isolation forest": "A detector that cuts the data at random. Unusual rows are separated from the rest in fewer cuts.",
    "principal component": "A new column built as a blend of the old ones, chosen to capture as much of the variation as possible.",
    "explained variance": "The share of the data's spread that the kept components still describe.",
    "forecast horizon": "How far ahead the forecast must reach.",
    "naive forecast": "Simply repeating the last value (or the last cycle). The score every forecasting model must beat.",
    "autocorrelation": "How much a series resembles itself some steps earlier. High at step 7 for daily data means a weekly rhythm.",
    "seasonality": "A pattern that repeats at a fixed interval, such as busy Fridays or a December peak.",
    "rolling forecast": "Forecasting from one point in the past, checking against what happened, then moving forward and repeating.",
    "TF-IDF": "A way of turning text into numbers: each word counts more the more often it appears in a row and the fewer rows it appears in.",
})


def S(title, text, example, simple, terms=()):
    lessons.SIMPLE[title] = simple
    return lessons.slide(title, text, example, terms)


def prepare_slides(f, goal):
    words = {"cluster": "group", "anomaly": "unusual-row", "reduce": "component"}[goal]
    return [
        S("Models are fussy eaters",
          "Most methods want numbers only, no empty cells, and nothing that identifies a row. Preparing the data means "
          "handing them exactly that.",
          "A chef washes, peels and chops before cooking. Nobody throws whole vegetables in the pot.",
          "Models only understand tidy numbers, so we clean the data into that shape."),
        S("Filling the gaps sensibly",
          "Empty numbers are filled with the median, the typical value, which extreme values cannot drag around. Empty "
          "text is marked ‘(missing)’, because being missing can itself be a clue.",
          "Salaries in a team with one CEO: the average looks rich, the median describes the typical person.",
          "Blank cells get a sensible fill so the model can still use that row.", ("median", "missing value")),
        S("Scaling decides who counts",
          f"Finding {words}s works by measuring distances between rows. If one column is in thousands and another in single "
          "digits, the big one decides everything. Scaling puts every column on the same footing first. Without an answer "
          "to check against, this one choice quietly shapes the whole result.",
          "Comparing people by height in millimetres and age in years: height wins every time, unless you rescale.",
          "Put all columns on the same scale so none shouts louder than the others.", ("scaling",)),
    ]


def lesson(goal, key, project):
    f = lessons.facts(project)
    values = project.values
    t = f["target"]

    if key in ("prepare",) and goal in ("cluster", "anomaly", "reduce"):
        return prepare_slides(f, goal)

    if goal == "cluster":
        if key == "task":
            return [
                S("Finding groups nobody labelled",
                  f"Clustering sorts your {f['rows']:,} rows into groups of look-alikes, without being told what any group means. "
                  "It answers the question: what natural types exist in here?",
                  "A shop owner who sorts receipts into piles by eye is clustering. Nobody told them the piles; they found them.",
                  "The computer sorts similar rows together on its own. You decide what the piles mean.", ("clustering",)),
                S("No answer key, so how do we judge?",
                  "With no correct answers to compare against, a grouping is judged by whether the groups are clearly apart, "
                  "whether they stay the same when the data changes, and whether a person can describe each one.",
                  "Sorting books onto shelves is good if every shelf makes sense and a different helper would sort them nearly the same way.",
                  "There is no answer sheet. A good grouping is clear, steady and makes sense to a person.", ("silhouette score",)),
                S("How many groups can you act on?",
                  "The number of groups is your choice. More groups fit the data more tightly but are harder to use. Think about "
                  "what you would do differently for each one.",
                  "A café can run three special offers, not thirty.",
                  "Pick a number of groups you could really do something with."),
            ]
        if key == "model":
            return [
                S("Three ways to make groups",
                  "K-means drops k centres on the data and moves them until each row belongs to its nearest centre. A Gaussian "
                  "mixture imagines overlapping blobs and gives each row a most likely blob. Hierarchical clustering starts with "
                  "every row alone and keeps merging the two closest groups.",
                  "K-means: pins on a map, each house goes to its nearest pin. Hierarchical: neighbours join into streets, streets into districts.",
                  "Three ways of sorting: by nearest centre, by overlapping blobs, or by merging neighbours step by step."),
                S("A score for how clear the groups are",
                  "The silhouette score compares each row's distance to its own group with its distance to the nearest other "
                  "group. Close to 1 means clearly separate. Below about 0.25 means there is little real structure, and the "
                  "groups are a convenient slicing.",
                  "A row sitting in the middle of its own group scores high. A row on the border between two groups scores about zero.",
                  "A score from -1 to 1 for how clearly separated the groups are. Low means the groups blur together.", ("silhouette score",)),
                S("Do the groups survive a reshuffle?",
                  "A real group should reappear if you cluster a different part of the data. We refit on two random parts and "
                  "check whether the same rows end up together. Groups that vanish are noise.",
                  "If two different people sort the same pile of photos and agree, the piles are probably real.",
                  "Sort twice on different parts of the data. If the groups match, they are probably real."),
            ]
        if key == "evaluate":
            return [
                S("Describing a group in words",
                  "A group is only useful if you can say what makes it different. For each group we list the columns where it "
                  "stands out from everyone else, in your own units. Your job is then to name it and decide what it means.",
                  "‘Group 2: short tenure, month-to-month plan, high monthly charges’ is a description. ‘New and price-sensitive’ is the name you give it.",
                  "For each group we show what is special about it. You give it a name."),
                S("A group is a hypothesis, not a fact",
                  "Clustering shows who is similar on the columns you gave. It does not show that they behave differently, or "
                  "that treating them differently would help. If you have a column you trust, we compare the groups with it.",
                  "People who buy similar books are not necessarily a ‘reading club’. You would need to ask them.",
                  "The groups say who looks alike, not what they will do. You still have to test that."),
            ]
        if key == "recommend":
            return [
                S("From groups to action",
                  "A grouping matters only if it changes what someone does. Pick one group, do something different for it, and "
                  "compare with a similar group you left alone. That experiment is the real test.",
                  "Send a special offer to one segment and not another, then see whether sales differ.",
                  "Try something on one group and nothing on another. Then compare."),
                S("Say the limits out loud",
                  "The groups depend on the columns, the scaling and the method you chose. Different choices give different "
                  "groups. In an interview, name those choices and how you checked them.",
                  "A good scientist ends a report with ‘what could have gone differently’.",
                  "Be honest that other choices would give other groups, and say how you checked yours."),
            ]

    if goal == "anomaly":
        if key == "task":
            return [
                S("What counts as unusual?",
                  f"An anomaly is a row that differs from most of your {f['rows']:,} rows. It could be fraud, a faulty sensor, a "
                  "typing mistake, or a rare but perfectly normal case. The data can say that a row is unusual, never why it matters.",
                  "A bank card used in two countries within an hour is unusual. Whether it is theft takes a phone call.",
                  "The computer finds rows that look different from the rest. A person decides whether that is a problem.", ("anomaly",)),
                S("How many can you review?",
                  "You choose how many rows to flag. Every flagged row needs a person to look at it, so the number is set by "
                  "how many reviews you can afford, and by how common real problems are.",
                  "A security guard who gets 500 alarms a night stops listening to all of them.",
                  "Flag only as many rows as someone can really check."),
            ]
        if key == "model":
            return [
                S("Three ways to spot the odd one out",
                  "A z-score rule flags rows where one column is far from its average. An isolation forest cuts the data at "
                  "random: unusual rows are cut off from the rest in fewer steps. Local outlier factor asks whether a row sits "
                  "in a much emptier neighbourhood than its neighbours do.",
                  "In a crowd, someone standing alone in a field is easy to point out; you need few directions to describe where.",
                  "Three ways to find the odd rows: far from average, easy to cut off, or lonely compared with neighbours.",
                  ("isolation forest",)),
                S("Judging without an answer key",
                  "If you have a column that marks known cases, we check how well each method ranks them, though the method "
                  "never saw it. If not, we check how consistent each method is when fitted on different parts of the data. "
                  "Consistent is not the same as right.",
                  "Two weather forecasters who always agree with themselves may still both be wrong.",
                  "With no answer sheet we can only check that a method gives steady results, not that they are correct."),
            ]
        if key == "evaluate":
            return [
                S("Read the reasons",
                  "For each flagged row we show which columns are furthest from typical. That turns a bare alarm into something "
                  "a reviewer can check in seconds.",
                  "‘Your electricity use tonight is five times your usual’ is more useful than a red light.",
                  "Each flagged row comes with the reason it looked odd."),
                S("Unusual is not the same as wrong",
                  "The share you flagged is a setting, so it says nothing about how many rows are truly bad. Rare, legitimate "
                  "cases are flagged too. Only a person can say which flags matter, and recording their answers makes the next "
                  "model better.",
                  "A customer buying a car for cash is unusual and perfectly fine.",
                  "A flag means ‘look at this’, not ‘this is bad’."),
            ]
        if key == "recommend":
            return [
                S("Close the loop",
                  "Have people review a sample of flags and record which were real problems. That gives you labels, which make "
                  "the next version far better, and lets you finally measure precision.",
                  "A spam filter improves because people press ‘this is spam’ and ‘this is not spam’.",
                  "Ask reviewers to mark which flags were real. That turns guesses into measurements."),
                S("Say the limits out loud",
                  "Name the limits: unusual is not wrong, the flagged share was a choice, and without known examples we could "
                  "only check consistency. Saying what you could not prove shows you understand what you did.",
                  "A good scientist ends a report with ‘what we could not conclude’.",
                  "Be honest about what you could not prove."),
            ]

    if goal == "reduce":
        if key == "task":
            return [
                S("Many columns, few ideas",
                  f"Your {f['cols']} columns often say overlapping things: bigger houses have more rooms and cost more. "
                  "Dimensionality reduction rewrites them as a few new columns that keep most of the information.",
                  "Height and weight move together, so one ‘build’ number captures much of both.",
                  "Many columns repeat each other. We squeeze them into a few that keep most of the story.",
                  ("principal component",)),
                S("How much to keep?",
                  "Keeping everything defeats the point, and keeping too little throws away real signal. A common rule is to "
                  "keep enough components to hold 90% of the variation. For a flat picture you need only two.",
                  "A summary of a book keeps the plot and drops the descriptions.",
                  "Keep enough to hold the main story, and drop the rest.", ("explained variance",)),
            ]
        if key == "model":
            return [
                S("Components, in order of importance",
                  "The first component is the single blend of columns that varies most across your rows. The second captures "
                  "the most of what is left, at a right angle to the first, and so on. Each one adds less than the last.",
                  "Describing a room: its length tells you most, its width tells you what the length missed, its height adds the least.",
                  "Each new component adds a little less than the one before it."),
                S("Look for the elbow",
                  "Plot how much variation is kept as components are added. The curve rises fast and then flattens. The bend, "
                  "the elbow, is where extra components stop being worth keeping.",
                  "The first few spoonfuls of sugar change the tea. The tenth is wasted.",
                  "Stop adding components when the curve flattens out.", ("explained variance",)),
            ]
        if key == "evaluate":
            return [
                S("What each component means",
                  "A component is a blend of the original columns. The loadings list which columns it is mostly made of and in "
                  "which direction. Reading them lets you give a component a human name, but the name is your interpretation.",
                  "‘Component 1: high income and high spending’ could be called ‘wealth’, but PCA never said so.",
                  "Each component is a recipe of the old columns. You decide what to call it."),
                S("What did we throw away?",
                  "Rebuild each row from only the kept components and compare with the original. The difference is the "
                  "reconstruction error: the detail the summary lost.",
                  "A compressed photo looks like the original, until you zoom in on what was lost.",
                  "Rebuild the rows from the summary and see how close they come to the originals."),
            ]
        if key == "recommend":
            return [
                S("Using the components",
                  "Components can be plotted to see structure, used as inputs to another model, or used to remove columns that "
                  "just repeat each other. Always compare a model with and without them to see if they helped.",
                  "A summary table is handy only if you still reach the same decisions.",
                  "Try your next step with and without the new columns, and keep what works better."),
                S("Say the limits out loud",
                  "Components are blends, harder to explain than the original columns. Some variation was thrown away, and PCA "
                  "only sees straight-line relationships. Name those limits.",
                  "A good scientist ends a report with ‘what we could not conclude’.",
                  "Say that the new columns are harder to explain and that some detail was lost."),
            ]

    if goal == "forecast":
        word = lessons_word(project)
        if key == "task":
            return [
                S("Predicting the future from the past",
                  f"A forecast uses the history of ‘{t}’ to say what it will be next. Because the rows have a time order, the "
                  "rules change: you must never use the future to predict the past, and the newest data is the most honest test.",
                  "A weather forecaster uses yesterday's and today's weather, never tomorrow's, to forecast tomorrow.",
                  "We use the past to guess the future, and we never peek ahead."),
            S("How far ahead?",
                  f"The forecast horizon is how many {word}s ahead you need. Short horizons are usually accurate and long ones "
                  "uncertain. Choose the distance that someone will really plan with.",
                  "A shop orders stock a week ahead, so a 7-day forecast is the one that matters.",
                  "Pick the distance people really plan for. Further ahead is always less certain.", ("forecast horizon",)),
                S("Choosing how errors are counted",
                  f"For a number like ‘{t}’ you pick a ruler. MAE says every unit of error counts the same. RMSE punishes big "
                  "misses much harder. Pick RMSE when one large miss is far worse than several small ones.",
                  "A delivery estimate that is 5 minutes late five times is fine. One that is 2 hours late once ruins a day.",
                  "Decide how much one big mistake should matter compared with several small ones.", ("MAE", "RMSE")),
            ]
        if key == "data":
            return [
                S("Gaps and repeats in time",
                  "Time series go wrong in particular ways: days with no value, two values on one date, a sudden jump when "
                  "the counting method changed. We check for each before any model sees the series.",
                  "A weather log that skips every holiday is not a record of the weather.",
                  "Check for missing days, double entries and sudden jumps before trusting the series."),
                S("Level, trend and cycle",
                  "A series usually blends a level, a slow trend up or down, a repeating cycle such as weekly or yearly, and "
                  "random noise. Knowing which are present tells you which models can work.",
                  "Ice-cream sales: a base level, rising each year, peaking every summer, jumping around day to day.",
                  "A series is a base level plus a slow drift, a repeating rhythm and some random wobble.", ("seasonality",)),
            ]
        if key == "split":
            return [
                S("Test on the future, not on a random sample",
                  f"We lock away the most recent {word}s as the final test and train on everything before. A random split would "
                  "let the model learn from days after the ones it is asked to predict, which makes it look better than it is.",
                  "Predicting Tuesday while knowing Wednesday and Thursday is not forecasting.",
                  "Hide the most recent data as the exam. Learn only from what came before it.", ("test set",)),
                S("Rolling forecasts: many small exams",
                  "Instead of one forecast, we make several: pretend it is an earlier date, forecast ahead, check against what "
                  "happened, then move forward and repeat. Each forecast uses only earlier data, so none cheats.",
                  "A trainee takes five mock exams, each on a different week's material, before the real one.",
                  "Pretend to forecast from several past dates and check each one.", ("rolling forecast",)),
            ]
        if key == "features":
            return [
                S("Yesterday helps predict today",
                  "The best clue to the next value is often the recent ones. A lag is the value some steps ago. Autocorrelation "
                  "measures how much a series resembles itself that many steps back, which tells us which lags are worth using.",
                  "If a café sold 200 coffees on the last three Mondays, next Monday looks like about 200.",
                  "Recent values are the best hints about the next one. We check which past steps matter most.",
                  ("autocorrelation",)),
                S("The calendar is a clue",
                  "Many patterns follow the calendar: busy weekends, a December peak, a lunchtime rush. Adding the weekday or "
                  "month as a signal lets a model learn them, but only if they really are in your data.",
                  "Umbrella sales rise in the rainy months every year.",
                  "Day of week and month of year can be useful hints, if there is a seasonal rhythm.", ("seasonality",)),
            ]
        if key == "model":
            return [
                S("Beat the naive forecast first",
                  "The naive forecast repeats the last value; the seasonal naive repeats the last cycle. They are surprisingly "
                  "hard to beat, and any model that cannot beat them is not worth using.",
                  "‘Tomorrow will be like today’ is right more often than people expect.",
                  "Repeating the past is a strong guess. A real model has to beat it.", ("naive forecast",)),
                S("Which model can see trends and cycles?",
                  "A linear model on recent values can continue a trend. Gradient boosting can learn curves but cannot go "
                  "beyond the levels it has seen, so it stalls on a rising series. Neither beats a plain repeat if the series is mostly noise.",
                  "A straight ruler extends a rising line. A flexible curve only copies what is already drawn.",
                  "Some models can continue a rise, some cannot. Simple repeats win when there is mostly noise."),
            ]
        if key == "evaluate":
            return [
                S("One honest exam",
                  "The test stretch is forecast in rolling windows, each from data just before it, then compared with what "
                  "really happened. Then the model is refit on everything to forecast the real future."
                  + (f" This stretch has already been used {project.state.get('test_looks', 0)} time(s), so treat the score with caution."
                     if project.state.get("test_looks") else ""),
                  "A mock exam you may retake as often as you like. The real exam counts once.",
                  "Now we use the hidden recent data once, for an honest score."),
                S("Reading error measures",
                  "MAE is the average miss in your own units. MAPE is the average percentage miss, easy to explain but undefined "
                  "when a true value is zero. MASE compares with a naive forecast: below 1 beats it, above 1 does not.",
                  "‘Off by about 40 units, or 8%, and better than repeating last week’ is a full sentence.",
                  "Three ways of saying how far off the forecast is. MASE below 1 means it beat the lazy guess."),
            ]
        if key == "recommend":
            return [
                S("A forecast is a range, not a promise",
                  "Every forecast has an error range, and the further ahead, the wider it gets. Show the range, not just the "
                  "single number, and replace the forecast with a fresh one as new data arrives.",
                  "‘Seventy per cent chance of rain’ is a forecast. ‘It will rain’ is a bet.",
                  "A forecast is a best guess with a margin of error. Update it as new data comes in."),
                S("Plan for the surprise",
                  "A model built on history cannot see what history never contained: a policy change, a pandemic, a new "
                  "competitor. Track forecast errors and agree in advance what you will do when they grow.",
                  "A shop's forecast knew nothing about the road works that closed its street.",
                  "A forecast cannot see events that never happened before. Watch the errors and be ready to react."),
            ]
    return None


def lessons_word(project):
    from mlos.guided.timeseries import describe_frequency

    freq = project.values.get("freq")
    return describe_frequency(freq) if freq else "step"


# ---------------------------------------------------------------------------------------------
# Real cases (only those we can state accurately and briefly)
# ---------------------------------------------------------------------------------------------

STORIES = {
    ("cluster", "task"): {
        "title": "John Snow's cholera map",
        "what": "In the 1854 cholera outbreak in London's Soho, physician John Snow marked each death on a street map. The "
                "deaths clustered around a water pump on Broad Street. He had the pump's handle removed, and the outbreak, "
                "already declining, ended.",
        "lesson": "A grouping can reveal what nobody asked about. But the map only pointed; Snow also went door to door to find out why.",
        "source": "Snow, On the Mode of Communication of Cholera, 1855",
    },
    ("cluster", "recommend"): {
        "title": "The Hertzsprung-Russell diagram",
        "what": "In the 1910s astronomers plotted stars by brightness against colour and saw them fall into distinct groups: a "
                "long band called the main sequence, plus giants and white dwarfs. The groups only became knowledge when "
                "physics explained how stars age.",
        "lesson": "A group you can see is a pattern, not an explanation. Naming it and explaining it is the real work.",
        "source": "Hertzsprung, 1911 and Russell, 1913",
    },
    ("anomaly", "task"): {
        "title": "The ozone hole and the ‘error’ filter",
        "what": "In 1985 British Antarctic Survey scientists reported a deep drop in Antarctic ozone. As often told, satellite "
                "data processing had already marked such very low readings as suspect, and they were set aside until checked. "
                "The satellite data later confirmed the hole.",
        "lesson": "The most unusual value may be the most important one. Look at flagged rows before you throw them away.",
        "source": "Farman, Gardiner and Shanklin, Nature, 1985; NASA Ozone Watch",
    },
    ("reduce", "task"): {
        "title": "Eigenfaces",
        "what": "In 1991 Turk and Pentland showed that a face photo, thousands of pixels, could be described using a few dozen "
                "principal components found with PCA, each a ghostly average-looking face. This made automatic face recognition "
                "practical on the computers of the time.",
        "lesson": "Many columns can often be summarised by a few. But the components are blends, and are harder to explain than the originals.",
        "source": "Turk and Pentland, Journal of Cognitive Neuroscience, 1991",
    },
    ("forecast", "model"): {
        "title": "Simple methods beat machine learning, at first",
        "what": "In 2018 Makridakis and colleagues compared machine-learning methods with plain statistical ones on over a "
                "thousand monthly series from the M3 competition. The statistical methods were more accurate on every horizon "
                "they tested, and cheaper to run.",
        "lesson": "Always compare against a simple forecast. Complexity must earn its place.",
        "source": "Makridakis, Spiliotis and Assimakopoulos, PLOS ONE, 2018",
    },
}


# ---------------------------------------------------------------------------------------------
# Plain-language hints for every choice
# ---------------------------------------------------------------------------------------------

lessons.HINTS.update({
    ("goal", "predict"): "You have a column of known answers and want to guess it for new rows.",
    ("goal", "forecast"): "You have a number recorded over time and want to say what it will be next.",
    ("goal", "cluster"): "You have no answers. You want the computer to find natural groups, such as types of customer.",
    ("goal", "anomaly"): "You have no answers. You want the rows that look different from the rest.",
    ("goal", "reduce"): "You have many columns that overlap. You want a few that keep most of the story, to understand or plot.",
    ("target", NONE): "No answer column. The results will be judged by structure and stability instead of by comparison.",
    ("dates", "*"): "The date is split into year, month and weekday, so the model can see seasons and trends.",
    ("texts", "*"): "The most useful words become columns, weighted by how special each word is to that row.",
    ("method", "time"): "Tests on the newest rows, as real use would. Safer when the date matters.",
    ("order_by", "*"): "Rows are sorted by this column and the latest are locked away for the test.",
    ("kmax", "*"): "The search tries every count from 2 up to this number.",
    ("share", "*"): "How many of the most unusual rows to flag. Each one needs a person to look at it.",
    ("variance", "*"): "How much of the original variation the new columns must still describe.",
    ("algorithm", "kmeans"): "Drops k centres and assigns each row to the nearest. Fast and easy to explain.",
    ("algorithm", "gmm"): "Overlapping blobs of different widths. Handles groups that are not round.",
    ("algorithm", "agglomerative"): "Merges the two closest groups, step by step. Good for nested groups.",
    ("algorithm", "zscore"): "Flags a row if any one column is far from its average. Simple, a baseline to beat.",
    ("algorithm", "isolation_forest"): "Random cuts: unusual rows are separated quickly. A robust all-round default.",
    ("algorithm", "lof"): "Compares each row's neighbourhood with its neighbours'. Good at local oddities.",
    ("k", "*"): "The number of groups. More groups describe more detail but are harder to act on.",
    ("components", "*"): "How many new columns to keep. More keep more detail; fewer are simpler.",
    ("date", "*"): "The column that says when each value was recorded. The series follows it in time order.",
    ("horizon", "*"): "How far ahead the forecast must reach. Further ahead is always less certain.",
    ("aggregate", "mean"): "Two values on one date become their average. Suits rates, prices and temperatures.",
    ("aggregate", "sum"): "Two values on one date are added. Suits counts, sales and quantities.",
    ("aggregate", "last"): "The latest value on that date is kept. Suits balances and stock levels.",
    ("fill", "interpolate"): "A gap is filled with a straight line between its neighbours.",
    ("fill", "ffill"): "A gap is filled by repeating the last known value.",
    ("windows", "*"): "More windows make a steadier score but leave less history to learn from.",
    ("lags", "*"): "The model may look at the value this many steps earlier.",
    ("calendar", "yes"): "Adds weekday and month signals. Useful if the series has a weekly or yearly rhythm.",
    ("calendar", "no"): "The model sees only past values, not the calendar.",
    ("model", "naive"): "Repeats the last value. The simplest forecast and a strong baseline.",
    ("model", "seasonal_naive"): "Repeats the last full cycle, such as the same weekdays last week.",
})


# ---------------------------------------------------------------------------------------------
# Quiz coaching: why each wrong answer tempts, and a similar question to try
# ---------------------------------------------------------------------------------------------

def coach(start, traps, again):
    return (start, {"traps": traps, "again": again})


lessons.COACHING.extend([
    coach("Why test on the most recent rows",
          ["It is no quicker. The point is honesty.", "", "Recent rows can be messier. The reason is that real use looks forward."],
          {"question": "A model is trained on 2022 and 2023 and tested on a random sample from the same years. What is wrong?",
           "options": ["Nothing", "Some test rows come before training rows, so the model has seen their future", "The test is too small"],
           "answer": 1, "explanation": "Mixing past and future rows lets the model learn from the future it is meant to predict."}),
    coach("Income is in rupees",
          ["Importance has nothing to do with it. Distance counts raw differences, whichever column matters more.", "",
           "Distance is not unit-blind. It adds up raw differences, so units matter a great deal."],
          {"question": "Which step stops a column measured in thousands from dominating a distance-based method?",
           "options": ["Scaling", "One-hot encoding", "Dropping duplicates"], "answer": 0,
           "explanation": "Scaling rewrites every column onto the same scale."}),
    coach("There is no answer column. How can you tell",
          ["There are no correct answers to compare with, which is the whole point of this kind of problem.", "",
           "More groups usually score closer to the data but are harder to use, so more is not better."],
          {"question": "Two analysts cluster the same customers and get almost identical groups. What does that suggest?",
           "options": ["The groups are probably real", "Both are wrong", "Nothing"], "answer": 0,
           "explanation": "Groups that survive different attempts are more likely to be genuine structure."}),
    coach("The best silhouette score is 0.12",
          ["A silhouette of 0.12 means groups overlap heavily, so they are anything but excellent.", "",
           "Nothing failed. The method ran, and the low score is its honest verdict."],
          {"question": "Silhouette scores for 2 to 8 groups are all between 0.05 and 0.1. What does that suggest?",
           "options": ["Pick the highest anyway", "The data has no clear groups", "Use more groups"], "answer": 1,
           "explanation": "A flat low profile says no number of groups fits the data much better than any other."}),
    coach("A manager asks: 'Is Group 2",
          ["Clustering cannot prove anything about behaviour, only similarity on the columns you gave.", "",
           "Algorithms number groups. Names come from people who know the subject."],
          {"question": "Customers in one cluster are similar in age and spending. Does it mean they will respond alike to an offer?",
           "options": ["Yes", "Not necessarily: it must be tested", "Only if the score is high"], "answer": 1,
           "explanation": "Similarity on some columns says nothing about response. An experiment does."}),
    coach("Your analysis found three customer groups",
          ["A high score shows clear structure, not that the structure is useful.", "",
           "Convergence only means the algorithm stopped, not that the result matters."],
          {"question": "A new fraud detector flags 100 rows. How do you learn whether it is any good?",
           "options": ["Check its score", "Have people review a sample and record which were real", "Flag more rows"], "answer": 1,
           "explanation": "Only real outcomes show whether acting on a result helps."}),
    coach("A model flags a transaction as unusual",
          ["Unusual only means different from most. Plenty of rare things are honest.", "",
           "A flagged row may be perfectly correct, just rare."],
          {"question": "A shop's sales jump on one day. The detector flags it. What is the best next step?",
           "options": ["Delete it", "Find out what happened that day", "Ignore all flagged rows"], "answer": 1,
           "explanation": "The flag is a prompt to look. It may be a sale, a holiday or a data mistake."}),
    coach("Two detectors flag completely different rows",
          ["Different answers do not mean broken. Each method has its own idea of unusual.", "",
           "They flagged rows by construction. Different rows does not mean none."],
          {"question": "A z-score rule and an isolation forest agree on 90% of flags. What does it suggest?",
           "options": ["The flags are probably clear-cut cases", "They are both wrong", "Nothing"], "answer": 0,
           "explanation": "Agreement between different methods is mild evidence that the rows really stand out."}),
    coach("You flag the top 2% most unusual rows",
          ["The 2% came from you, not from the data. It would be 2% for any data.", "",
           "A better detector changes which rows are flagged, not how many."],
          {"question": "You flag the top 5% instead of 2%. What changes?",
           "options": ["More rows to review, with more false alarms", "Nothing", "Fewer problems"], "answer": 0,
           "explanation": "A higher share finds more real cases and raises more false alarms."}),
    coach("Two of your columns say almost the same thing",
          ["PCA is made to combine columns that move together, not to keep both.", "",
           "PCA is not random. It looks for the directions of greatest variation."],
          {"question": "Height in cm and height in inches are both in the data. What does PCA do with them?",
           "options": ["Treats them as one idea", "Ignores them", "Gives each its own component"], "answer": 0,
           "explanation": "They are perfectly correlated, so one component carries both."}),
    coach("The first two components keep 40%",
          ["A 2D picture shows only the variation the two components keep, here 40%.", "",
           "The plot is correct; it is just partial."],
          {"question": "Two groups overlap in a 2D PCA plot that keeps 35% of the variation. What can you say?",
           "options": ["They are not different", "They may still differ in the part the plot dropped", "PCA failed"], "answer": 1,
           "explanation": "Overlap in a partial view does not mean overlap in the full data."}),
    coach("Component 1 is mostly 'income' and 'spend'",
          ["PCA finds variation, not concepts. A name is your reading of it.", "",
           "Components do have meaning: it just comes from the columns that make them up."],
          {"question": "Who decides what a component should be called?",
           "options": ["PCA", "The person reading the loadings", "The scaling step"], "answer": 1,
           "explanation": "The loadings show which columns contribute. The name is human interpretation."}),
    coach("You are forecasting next month's sales",
          ["A random sample lets the model see months after the ones it predicts.", "",
           "Testing on training data scores memory, not forecasting."],
          {"question": "You forecast December from January to November, then test on that December. Is that fair?",
           "options": ["Yes, it only used earlier data", "No, December was in the training data", "Only for linear models"], "answer": 0,
           "explanation": "The model never saw December and used only earlier months, which is how a real forecast works."}),
    coach("A shop has no sales recorded on Sundays",
          ["Drawing a line between Saturday and Monday would invent Sunday sales that never happened.", "",
           "Deleting Mondays throws away real data."],
          {"question": "A sensor was off for a week. Should the week be filled with zeros?",
           "options": ["Yes, always", "Only if zero is a true reading, otherwise it is unknown", "Never fill anything"], "answer": 1,
           "explanation": "Zero means ‘measured nothing’. Missing means ‘not measured’. They are different."}),
    coach("Why is shuffling the rows before splitting wrong",
          ["Speed is unaffected. The problem is leakage of the future.", "",
           "Shuffled rows keep their dates. The issue is which rows end up in training."],
          {"question": "Why are neighbouring days dangerous to split apart?",
           "options": ["They are almost the same, so the model can copy a neighbour", "They are different", "They have no dates"], "answer": 0,
           "explanation": "If yesterday is in training, predicting today is nearly a copy."}),
    coach("Which of these is a valid feature for forecasting tomorrow's sales",
          ["Tomorrow's temperature will not be known until tomorrow, so it cannot feed a forecast made today.", "",
           "The yearly average includes days after tomorrow, so it contains the future."],
          {"question": "To forecast next week's demand, which input is allowed?",
           "options": ["Last week's demand", "Next week's weather, once it happens", "The total including next week"], "answer": 0,
           "explanation": "Only what is known when the forecast is made can be used."}),
    coach("Your model's forecast error is 8%",
          ["8% sounds low, but only compared with something. The simple forecast does better.", "",
           "Piling on features rarely fixes a model that cannot beat a naive forecast."],
          {"question": "A fancy model scores MASE 1.1. What does that mean?",
           "options": ["It beats naive by 10%", "It is slightly worse than naive", "It is perfect"], "answer": 1,
           "explanation": "MASE above 1 means the naive forecast did better."}),
    coach("A sudden event never seen in your data",
          ["Models cannot adapt to what they have never seen.", "",
           "Unseen events reduce accuracy, they do not improve it."],
          {"question": "What is a sensible response when forecast errors suddenly grow?",
           "options": ["Ignore it", "Investigate what changed, and refit", "Trust the model more"], "answer": 1,
           "explanation": "Growing errors signal that the world has changed since the model was built."}),
])


def lesson_extra(project, key):
    """Slides added to the ordinary prediction route when the data calls for them (dates, free text)."""
    from mlos.guided.pipeline import date_columns, text_columns

    columns = [c for c in project.data.columns if c != project.values.get("target")]
    frame = project.data[columns]
    if key == "split" and date_columns(frame):
        return [S("When the order of time matters",
                  "Your file has a date column. If the model will be used on future rows, the honest test is the most recent "
                  "rows, not a random sample. A random split lets it learn from rows after some of the ones it is tested on.",
                  "A model that predicts last week using this week's data looks brilliant and is useless.",
                  "If dates matter, test on the newest rows and train on the older ones.")]
    if key == "prepare":
        found = []
        if date_columns(frame):
            found.append(S("Dates carry seasons",
                           "A date written as text means nothing to a model, but its year, month and weekday often do. We "
                           "split each date into those parts so patterns such as seasons and weekends can be learned.",
                           "Sales on a Saturday in December are unlike sales on a Tuesday in February.",
                           "Turn a date into year, month and weekday so the model can notice the calendar."))
        if text_columns(frame):
            found.append(S("Turning words into numbers",
                           "A model cannot read sentences. We count words and weight each by how special it is to a row "
                           "(TF-IDF), so common words like ‘the’ count for little and telling words count for more.",
                           "In reviews, ‘refund’ says more about an unhappy customer than ‘the’ does.",
                           "Count the useful words in each sentence and turn the counts into numbers.", ("TF-IDF",)))
        return found
    return []
