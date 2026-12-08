"""`mlos guide`: a data science project, one explained stage at a time."""

from pathlib import Path

from mlos.cli.command import BaseCommand


class GuideCommand(BaseCommand):
    @property
    def name(self) -> str:
        return "guide"

    @property
    def help(self) -> str:
        return "Solve a data science problem stage by stage, learning as you go."

    @property
    def epilog(self) -> str:
        return (
            "Examples:\n"
            "  mlos guide churn_project --data churn.csv   start\n"
            "  mlos guide churn_project                    continue\n"
            "  mlos guide churn_project --back model       redo from a stage\n"
            "  mlos guide churn_project --predict new.csv  score new rows"
        )

    def register_args(self, parser) -> None:
        parser.add_argument("folder", help="Project folder")
        parser.add_argument("--data", help="CSV file, needed to start a new project")
        parser.add_argument("--back", metavar="STAGE", help="Redo this stage and the ones after it")
        parser.add_argument("--predict", metavar="CSV", help="Predict for new rows with the finished model")

    def handle(self, args, engine) -> int:
        from mlos.guided import report, terminal
        from mlos.guided.project import STATE_FILE, Project

        folder = Path(args.folder)
        if (folder / STATE_FILE).exists():
            if args.data:
                raise ValueError("This project already exists. Run it without --data.")
            project = Project(folder)
        elif args.data:
            project = Project.create(folder, args.data)
        else:
            raise ValueError("To start a new project, add --data your_file.csv")

        if args.predict:
            output = folder / "predictions.csv"
            report.predict(project, args.predict).to_csv(output, index=False)
            print(f"Predictions written to {output}")
            return 0
        if args.back:
            project.go_back(args.back)
        terminal.run(project)
        return 0
