"""Quick walkthrough of the API. Run with: python demo.py"""
import json
import os

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.core.management import call_command  # noqa: E402

call_command("migrate", verbosity=0)

from planner.boards import BoardService  # noqa: E402
from planner.teams import TeamService  # noqa: E402
from planner.users import UserService  # noqa: E402


def call(fn, **payload):
    return json.loads(fn(json.dumps(payload)))


users, teams, boards = UserService(), TeamService(), BoardService()

suffix = os.urandom(2).hex()  # so the demo can be run more than once
ana = call(users.create_user, name=f"ana_{suffix}", display_name="Ana Rao")["id"]
ben = call(users.create_user, name=f"ben_{suffix}", display_name="Ben Cole")["id"]
team = call(teams.create_team, name=f"payments_{suffix}", description="Payments squad", admin=ana)["id"]
call(teams.add_users_to_team, id=team, users=[ben])

board = call(boards.create_board, name="Sprint 1", description="First sprint", team_id=team)["id"]
first = call(boards.add_task, board_id=board, title="Design schema", description="Tables and indexes", user_id=ana)["id"]
call(boards.add_task, board_id=board, title="Write API", description="REST endpoints for invoices", user_id=ben)
call(boards.update_task_status, id=first, status="COMPLETE")

result = call(boards.export_board, id=board)
print("exported to out/" + result["out_file"])
