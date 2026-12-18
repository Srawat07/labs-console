# Labs Console

## The Plan

BabsonAI Labs is the small AI consulting lab from my database project, and the two founders are the users: before a client call they want one screen that says how a project stands, without opening spreadsheets. The outside person who will try it is a friend who manages client work at his own job and has never seen this course.

The person picks a project from a dropdown. They see the project's open and overdue tasks, its spending against budget, and the upcoming US public holidays that will shrink the remaining working days before those task deadlines.

One table holds real data: `us_holidays`, the official US public holidays fetched by my own Python script from the Nager.Date public holidays API (https://date.nager.at), which I opened and read in the browser first. The rest of the database is the BabsonAI Labs schema I designed in my database project: people, projects, assignments, tasks, and expenses, with generated data.

The answer comes from at least two of my tables joined: `tasks` joined to `projects` for the chosen project's workload, and task due dates set against `us_holidays` to flag deadlines that land on or right after a holiday.

The AI step writes a short plain-English status note about the chosen project, from the same numbers on the screen, that a founder can paste into an email. The product needs it because the founders write to non-technical clients, and the note has to change whenever the project's numbers do.

## How to use it

**Live product: https://labs-console.onrender.com** (a free Render instance, so the first load after a quiet period can take up to a minute to wake).

To run it from this repository instead:

1. Open this folder in a terminal.
2. `uv sync`
3. `uv run python db/build.py`
4. `uv run marimo run app.py`

For the founder using it: pick a project from the dropdown. The page shows the money against the budget, every open task and who holds it, the deadlines that collide with a US holiday, and a button that drafts the client status note for you.

Walkthrough video: [walkthrough video on WebEx](https://babson.webex.com/recordingservice/sites/babson/recording/825c768191954caba7dabc27d1b4cfd8/playback)

## The person who tried it

To be filled in this week, after a friend outside the course (he manages client work at his job) tries the live link: who he is, what he did, and what he asked.

## How I know these numbers are right

The "spent" number on the project screen comes from SQL (the `project_spend` view). The cell under "How I know these numbers are right" in `app.py` recomputes it a second, independent way: polars reads the same `db/data/expenses.csv` the database is built from, a plain Python loop adds up the chosen project's rows, and the page prints both numbers with whether they agree. For Project Atlas they both read 24,562.00, and the check re-runs for whichever project is picked.

## My SQL join and my AI step

**The join.** The "Holiday crunch" cell in `app.py` runs one query that joins two of my tables: `tasks` and `us_holidays`. For the chosen project's open tasks, it keeps every pair where a nationwide US holiday falls between the books' date (November 16, 2026) and the task's due date. In my own words: for each unfinished task, it asks the holiday calendar "does a no-work day sit inside this task's remaining runway?", and returns the task with the holiday's name and date when the answer is yes. The user's project choice enters the query as a `?` parameter, never pasted into the SQL text. (The open-tasks table also joins `tasks` to `people` the same way, to put a name beside every task.)

**The AI step.** The "Client status note" cell sends the numbers already on the screen (budget, spent, share, open and overdue counts, holiday collisions) to a model through OpenRouter and shows the four-sentence note that comes back. The product needs it because the founders write to non-technical clients: the note has to say what the numbers mean in plain words, and it has to change whenever the data does, which a canned paragraph cannot. The key is read from the environment (`.env` locally, the service settings on Render) and never appears in the code.

## One piece of AI output I did not accept as-is

My agent's first version of the date-filtered queries wrote the cutoff as `DATE ?`, a date literal built from a parameter. DuckDB's parser refuses that form, so the app crashed on its first full run. I had every date parameter changed to `CAST(? AS DATE)`, which keeps the user's value out of the SQL text and parses cleanly. I knew the fix was right because the whole notebook then ran top to bottom without an error and the join's row counts matched a hand check (12 open tasks before and after the people join; 2 task-holiday pairs across all projects, counted both in the app and in a separate script). The change is in every date-filtered query cell of `app.py`: each now reads `CAST(? AS DATE)`, committed with the build.

## Going further

A due date thirty days away is not thirty working days. The last section of `app.py` takes every open task of the chosen project and counts, in plain Python on top of the SQL results, the weekdays between the books' date and the due date, then drops the US holidays that land on those weekdays, and shows each task's true working-days runway, shortest first. It turns the holiday table from a warning into a number a founder can plan staffing with.
