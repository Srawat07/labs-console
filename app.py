# /// script
# requires-python = ">=3.12,<3.15"
# dependencies = [
#     "marimo",
# ]
# ///
"""Labs Console: one screen per project for the BabsonAI Labs founders."""

import marimo

__generated_with = "0.24.2"
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo

    return (mo,)


@app.cell
def _():
    import os

    import duckdb
    import altair as alt
    import polars as pl
    import requests
    from dotenv import load_dotenv

    _env_loaded = load_dotenv()
    return alt, duckdb, os, pl, requests


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # Labs Console

    One screen that says how a BabsonAI Labs project stands: the work still open,
    the money against the budget, and the US holidays that will shrink the days
    left before deadlines. Pick a project below; every number on the page follows
    your choice. The lab's books run through **November 16, 2026**, so the console
    reads the calendar from that day.
    """)
    return


@app.cell
def _(duckdb, mo):
    database = mo.notebook_dir() / "db" / "database.duckdb"

    def ask(sql, params=None):
        with duckdb.connect(database, read_only=True) as _con:
            if params is None:
                return _con.sql(sql).pl()
            return _con.execute(sql, params).pl()

    return (ask,)


@app.cell
def _():
    as_of = "2026-11-16"
    return (as_of,)


@app.cell
def _(ask, mo):
    _projects = ask(
        "SELECT project_id, project_name FROM projects ORDER BY project_name"
    )
    _options = {}
    for _row in _projects.iter_rows(named=True):
        _options[_row["project_name"]] = _row["project_id"]
    project_picker = mo.ui.dropdown(
        options=_options, value=list(_options.keys())[0], label="Project"
    )
    project_picker
    return (project_picker,)


@app.cell
def _(as_of, ask, mo, project_picker):
    _pid = project_picker.value

    money = ask(
        """
        SELECT project_name, client, status, budget_dollars, spent_dollars, share_of_budget
        FROM project_spend
        WHERE project_id = ?
        """,
        [_pid],
    ).row(0, named=True)

    task_counts = ask(
        """
        SELECT
            COUNT(*) FILTER (WHERE completed_date IS NULL) AS open_tasks,
            COUNT(*) FILTER (WHERE completed_date IS NULL AND due_date < CAST(? AS DATE)) AS overdue_tasks
        FROM tasks
        WHERE project_id = ?
        """,
        [as_of, _pid],
    ).row(0, named=True)

    _client = money["client"] if money["client"] is not None else "internal"
    mo.md(
        f"""
        ## {money["project_name"]}
        **Client:** {_client} &nbsp;&nbsp; **Status:** {money["status"]}

        | budget | spent | share of budget | open tasks | overdue |
        |---:|---:|---:|---:|---:|
        | {money["budget_dollars"]:,.0f} | {money["spent_dollars"]:,.0f} | {float(money["share_of_budget"]):.0%} | {task_counts["open_tasks"]} | {task_counts["overdue_tasks"]} |
        """
    )
    return money, task_counts


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""### Open tasks and who holds them""")
    return


@app.cell
def _(as_of, ask, project_picker):
    open_tasks = ask(
        """
        SELECT
            t.task_id,
            t.description,
            t.due_date,
            CASE WHEN t.due_date < CAST(? AS DATE) THEN 'overdue' ELSE 'open' END AS standing,
            COALESCE(p.first_name || ' ' || p.last_name, 'unassigned') AS assignee
        FROM tasks AS t
        LEFT JOIN people AS p ON p.person_id = t.assignee_id
        WHERE t.project_id = ? AND t.completed_date IS NULL
        ORDER BY t.due_date
        """,
        [as_of, project_picker.value],
    )
    open_tasks
    return (open_tasks,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Holiday crunch

    Open tasks whose runway to the deadline contains a US public holiday:
    a day the team will not work, between the books' date and the due date.
    The holidays come from the official list the product downloads itself.
    """)
    return


@app.cell
def _(as_of, ask, project_picker):
    crunch_tasks = ask(
        """
        SELECT
            t.task_id,
            t.description,
            t.due_date,
            h.holiday_name,
            h.holiday_date
        FROM tasks AS t
        JOIN us_holidays AS h
            ON h.holiday_date >= CAST(? AS DATE)
            AND h.holiday_date <= t.due_date
        WHERE t.project_id = ? AND t.completed_date IS NULL
        ORDER BY t.due_date, h.holiday_date
        """,
        [as_of, project_picker.value],
    )
    crunch_tasks
    return (crunch_tasks,)


@app.cell
def _(as_of, ask, mo):
    _next_holidays = ask(
        """
        SELECT holiday_date, holiday_name
        FROM us_holidays
        WHERE holiday_date >= CAST(? AS DATE)
        ORDER BY holiday_date
        LIMIT 3
        """,
        [as_of],
    )
    _lines = []
    for _row in _next_holidays.iter_rows(named=True):
        _lines.append(f"- **{_row['holiday_date']}** {_row['holiday_name']}")
    mo.md("**Next three holidays on the calendar:**\n" + "\n".join(_lines))
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""### Every project against its budget""")
    return


@app.cell
def _(alt, ask):
    _spend = ask(
        "SELECT project_name, share_of_budget FROM project_spend ORDER BY share_of_budget DESC"
    )
    budget_chart = (
        alt.Chart(_spend)
        .mark_bar()
        .encode(
            x=alt.X("share_of_budget:Q", title="share of budget spent", axis=alt.Axis(format="%")),
            y=alt.Y("project_name:N", title=None, sort="-x"),
        )
        .properties(height=280)
    )
    budget_chart
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Client status note

    The founders write to non-technical clients. The button asks a model to turn
    the numbers above into a short note ready to paste into an email, so the note
    always matches the data on the screen.
    """)
    return


@app.cell
def _(mo):
    note_button = mo.ui.run_button(label="Draft the client status note")
    note_button
    return (note_button,)


@app.cell
def _(crunch_tasks, mo, money, note_button, open_tasks, os, requests, task_counts):
    _output = mo.md("*Click the button to draft the note.*")
    if note_button.value:
        _key = os.environ.get("OPENROUTER_API_KEY")
        if not _key:
            _output = mo.md(
                "*No `OPENROUTER_API_KEY` found. Add it to `.env` locally or to the"
                " service settings on Render, then click again.*"
            )
        else:
            _client_name = money["client"] if money["client"] is not None else "the lab"
            _facts = (
                f"Project: {money['project_name']} for {_client_name}. "
                f"Status: {money['status']}. "
                f"Budget {money['budget_dollars']:,.0f} dollars, spent {money['spent_dollars']:,.0f} "
                f"({float(money['share_of_budget']):.0%} of budget). "
                f"Open tasks: {task_counts['open_tasks']}, of which {task_counts['overdue_tasks']} are overdue. "
                f"{len(open_tasks)} open tasks are listed, {len(crunch_tasks)} task-holiday pairs show a "
                f"US public holiday between the books' date and a deadline."
            )
            _reply = requests.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers={"Authorization": f"Bearer {_key}"},
                json={
                    "model": "openai/gpt-4o-mini",
                    "messages": [
                        {
                            "role": "system",
                            "content": (
                                "You write short client status notes for a consulting lab."
                                " Four sentences at most, plain words, no hype, no bullet"
                                " points. State how the project stands, name the risk if"
                                " one shows in the numbers, and end with the next step."
                            ),
                        },
                        {"role": "user", "content": _facts},
                    ],
                },
                timeout=60,
            )
            if _reply.status_code == 200:
                _note = _reply.json()["choices"][0]["message"]["content"]
                _output = mo.md(f"> {_note}")
            else:
                _output = mo.md(
                    f"*The model call failed with status {_reply.status_code}; try again.*"
                )
    _output
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### How I know these numbers are right

    The "spent" figure above comes from SQL. The cell below recomputes it a
    second, independent way: polars reads the same `db/data/expenses.csv` the
    database was built from, a plain loop adds up the chosen project's rows,
    and the two numbers are compared on screen.
    """)
    return


@app.cell
def _(mo, money, pl, project_picker):
    _expenses = pl.read_csv("db/data/expenses.csv")
    _python_total = 0.0
    _rows_counted = 0
    for _row in _expenses.iter_rows(named=True):
        if _row["project_id"] == project_picker.value:
            _python_total = round(_python_total + _row["amount_dollars"], 2)
            _rows_counted = _rows_counted + 1
    _sql_total = round(float(money["spent_dollars"]), 2)
    mo.md(
        f"Python re-count over {_rows_counted} expense rows: **{_python_total:,.2f}**. "
        f"SQL view says: **{_sql_total:,.2f}**. "
        f"Agree: **{_python_total == _sql_total}**."
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Going further: real working days of runway

    A due date thirty days out is not thirty working days. For every open task
    of the chosen project, the cell below counts the weekdays between the
    books' date and the due date, then subtracts the US holidays that fall on
    those weekdays, in plain Python on top of the SQL results.
    """)
    return


@app.cell
def _(as_of, ask, open_tasks, pl, project_picker):
    from datetime import date, timedelta

    _holidays = set()
    for _row in ask("SELECT holiday_date FROM us_holidays").iter_rows(named=True):
        _holidays.add(_row["holiday_date"])

    _start = date.fromisoformat(as_of)
    _runway_rows = []
    for _task in open_tasks.iter_rows(named=True):
        _due = _task["due_date"]
        _days = 0
        _day = _start
        while _day <= _due:
            if _day.weekday() < 5 and _day not in _holidays:
                _days = _days + 1
            _day = _day + timedelta(days=1)
        _runway_rows.append(
            {
                "task_id": _task["task_id"],
                "description": _task["description"],
                "due_date": str(_due),
                "working_days_left": _days,
            }
        )
    if _runway_rows:
        runway = pl.DataFrame(_runway_rows).sort("working_days_left")
    else:
        runway = pl.DataFrame(
            {"task_id": [], "description": [], "due_date": [], "working_days_left": []}
        )
    runway
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ---
    Built by Sourabh Rawat for OIM7510. Database and product:
    [github.com/Srawat07/labs-console](https://github.com/Srawat07/labs-console)
    """)
    return


if __name__ == "__main__":
    app.run()
