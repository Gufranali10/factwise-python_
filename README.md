# Team project planner

Users, teams and project boards behind a plain Python API (JSON string in, JSON string out),
built on Django. The abstract classes in `user_base.py`, `team_base.py` and `project_board_base.py`
are implemented by `UserService`, `TeamService` and `BoardService` in the `planner/` app.

## Running it

    pip install -r requirements.txt
    python manage.py migrate
    python manage.py test planner.tests     # 19 tests
    python demo.py                          # small end to end run, writes a file to out/

Usage looks like this:

    from planner.users import UserService
    UserService().create_user('{"name": "ana", "display_name": "Ana"}')

(call `django.setup()` first when using it outside `manage.py`, see `demo.py`).

## Layout

    planner/models.py    User, Team, Board, Task
    planner/users.py     UserService
    planner/teams.py     TeamService
    planner/boards.py    BoardService
    planner/exporter.py  builds the text view for export_board
    planner/utils.py     request parsing + validation helpers
    planner/errors.py    InvalidInput / NotFound / Conflict (all PlannerError)
    planner/tests.py

## Choices

**Persistence.** Django's ORM on SQLite, with the database file at `db/planner.sqlite3`. I picked it
over hand-rolled JSON files because the uniqueness rules (user name, team name, board name per team,
task title per board) are enforced by the database, writes are atomic, and lookups by id or
"all boards of a team" use indexes rather than loading and scanning a whole file. Callers only ever
see the API. Constraints are checked in code first (for a clear error message) and also backed by
DB constraints, so two concurrent requests cannot both succeed.

**Errors.** Bad input raises `InvalidInput`, unknown ids raise `NotFound`, and rule violations
(duplicate names, closing a board with unfinished tasks, adding to a closed board) raise `Conflict`.
All three inherit from `PlannerError`, so a caller can catch one type.

**Thin services, shared helpers.** Parsing and field checks live in `utils.py` so each service
method reads as: parse, look things up, check rules, write.

**Export.** `export_board` writes `out/<board-name>-<id prefix>.txt`: header, team and dates, a
progress bar, tasks grouped into To Do / In Progress / Done with assignee and timestamps, and a
per-person workload table. Exporting again overwrites the same file for that board.

## Assumptions

* The spec gives user `display_name` a 64 char limit on create and 128 on update. I followed it as
  written, so the column is 128 wide.
* `display_name` is optional on create and defaults to the user name.
* `describe_user` returns a `description` field per the spec, but users have none, so it
  mirrors the display name. `display_name` is returned as well.
* `list_users`, `list_teams` also return the `id`, otherwise a caller has no way to learn it.
* The team admin is automatically a member, and cannot be removed from the team until another admin is set.
  Making someone admin adds them to the team.
* The "max 50" cap is applied to a team's total size, and to the length of one add/remove request.
  Adding someone already in the team is a no-op; removing someone who isn't is ignored. Unknown
  user ids fail the whole request and nothing is changed.
* `add_task` needs a `board_id` (the docstring doesn't mention one, but a task has to belong to a board).
  The assignee must be a member of the board's team.
* `creation_time` on boards and tasks is optional ISO 8601 and defaults to now. Naive values are read as UTC.
* A closed board is frozen: no new tasks, no status changes, and it can't be closed twice.
  Closing a board with no tasks is allowed.
* `list_boards` only returns OPEN boards, as the docstring says.
* Names and titles are trimmed, and compared case sensitively.
* Methods whose spec shows no return value return `{}`.
