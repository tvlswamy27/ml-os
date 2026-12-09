"""Run a guided project in the terminal, pausing at every stage."""

import textwrap

from mlos.guided.project import Project
from mlos.guided.stages import STAGES


class Quit(Exception):
    pass


def say(text="", indent=0):
    for line in str(text).split("\n"):
        print(textwrap.fill(line, width=100, initial_indent=" " * indent, subsequent_indent=" " * (indent + 2)))


def ask(prompt):
    try:
        answer = input(prompt).strip()
    except (EOFError, KeyboardInterrupt):
        raise Quit from None
    if answer.lower() in ("q", "quit"):
        raise Quit
    return answer


def choose(decision):
    values = [o.value for o in decision.options]
    say(f"\nDECIDE: {decision.prompt}")
    if not values:
        say("Nothing to choose here.", 2)
        return []
    recommended = decision.recommended if decision.multiple else [decision.recommended]
    for number, option in enumerate(decision.options, start=1):
        mark = "  <- recommended" if option.value in recommended else ""
        say(f"{number}. {option.label}{mark}", 2)
    say(f"Why: {decision.why}", 2)
    for option in decision.options:
        if option.hint and option.value in recommended:
            say(f"In real life: {option.hint}", 2)
    hint = "numbers separated by commas, 0 for none" if decision.multiple else "a number"
    while True:
        answer = ask(f"  Your choice ({hint}; Enter = recommended): ")
        if not answer:
            return decision.recommended
        if decision.multiple and answer == "0":
            return []
        try:
            numbers = [int(part) for part in answer.split(",")]
            if all(1 <= n <= len(values) for n in numbers) and (decision.multiple or len(numbers) == 1):
                picked = [values[n - 1] for n in numbers]
                return picked if decision.multiple else picked[0]
        except ValueError:
            pass
        say("Please type one of the numbers shown.", 2)


def quiz_user(quizzes):
    results = []
    for quiz in quizzes:
        say(f"\nCHECK YOURSELF: {quiz.question}")
        for number, option in enumerate(quiz.options, start=1):
            say(f"{number}. {option}", 2)
        answer = ask("  Your answer (Enter to skip): ")
        correct = answer == str(quiz.answer + 1)
        if answer:
            results.append(correct)
        say(("Correct. " if correct else f"The answer is {quiz.answer + 1}. ") + quiz.explanation, 2)
    return results


def run(project: Project):
    say("Type q at any prompt to stop. Your progress is saved after every stage.")
    try:
        while (stage := project.current_stage()) is not None:
            number = STAGES.index(stage) + 1
            say(f"\n{'=' * 100}\nSTAGE {number} of {len(STAGES)}")
            step = project.current_step()
            say(f"{step.title.upper()}\n{step.goal}\n")
            for slide in step.lesson:
                say(f"LESSON: {slide['title']}\n{slide['text']}")
                if slide["example"]:
                    say(f"For example: {slide['example']}", 2)
                say()
            say(f"IN SHORT: {step.learn}\n")
            say("WHAT I FOUND:")
            for finding in step.findings:
                say(f"- {finding}", 2)
            choices = {d.key: choose(d) for d in step.decisions}
            try:
                outcome = project.submit(choices)
            except ValueError as problem:
                say(f"\nThat did not work: {problem}")
                ask("Press Enter to try this stage again (q to stop): ")
                continue
            say("\nWHAT WAS DONE:")
            for line in outcome.done:
                say(f"- {line}", 2)
            results = quiz_user(outcome.quiz)
            if results:
                project.record_quiz(stage.key, results)
            if project.current_stage() is not None:
                ask("\nPress Enter for the next stage: ")
    except Quit:
        say("\nStopped. Run the same command again to continue.")
        return
    answers = [r for results in project.state["quiz"].values() for r in results]
    score = f" Quiz score: {sum(answers)} of {len(answers)}." if answers else ""
    say("")
    say("Project complete." + score)
    say(f"Read {project.folder / 'export' / 'interview_notes.docx'} to prepare for questions.")
