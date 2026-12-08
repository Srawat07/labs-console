# Labs Console

## The Plan

BabsonAI Labs is the small AI consulting lab from my database project, and the two founders are the users: before a client call they want one screen that says how a project stands, without opening spreadsheets. The outside person who will try it is a friend who manages client work at his own job and has never seen this course.

The person picks a project from a dropdown. They see the project's open and overdue tasks, its spending against budget, and the upcoming US public holidays that will shrink the remaining working days before those task deadlines.

One table holds real data: `us_holidays`, the official US public holidays fetched by my own Python script from the Nager.Date public holidays API (https://date.nager.at), which I opened and read in the browser first. The rest of the database is the BabsonAI Labs schema I designed in my database project: people, projects, assignments, tasks, and expenses, with generated data.

The answer comes from at least two of my tables joined: `tasks` joined to `projects` for the chosen project's workload, and task due dates set against `us_holidays` to flag deadlines that land on or right after a holiday.

The AI step writes a short plain-English status note about the chosen project, from the same numbers on the screen, that a founder can paste into an email. The product needs it because the founders write to non-technical clients, and the note has to change whenever the project's numbers do.

## How to use it

1. Open this folder in a terminal.
2. `uv sync`
3. `uv run marimo run <your-notebook>.py`, with the path to your notebook in place of `<your-notebook>.py`, angle brackets included.
