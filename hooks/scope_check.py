"""Codex UserPromptSubmit and Stop command hook."""
import json
import os
from pathlib import Path
import re
import sys


TURN = """Use the original user request and explicit corrections as the acceptance criteria.
When delegating, dispatch independent tasks in parallel within the available capacity.
At completion, give a short plain-text receipt, one field per line:
Outcome: complete or blocked
Evidence: concrete results for the requested outcomes
Drift: none, or the actual departure from the request
For blocked work include Remaining: and Blocker: on separate lines.
For drift include Reason:, Basis:, Scope verdict: and Scope evidence: on separate lines.
Respect any higher-priority instruction and stop on an explicit user interruption."""

REVIEW = """Compare each requested outcome with the observed result. Continue authorized work
that remains. Cross off only verified items in an existing checklist when editing it is
in scope. A different method can still satisfy the request. A missing outcome needs a
concrete blocker. Never invent a requirement or an acceptance criterion."""

SCOPE = """Apply the anti-slop scope-creep check. Compare actual changes or actions with
the original request, later corrections, and applicable documented requirements.
Have a read-only native reviewer check each departure for necessity or explicit
authorization. Provide the reviewer with the request and the actual evidence.
Record the reviewer's finding and its basis in Scope evidence. Use 'in scope' only
when every departure passes. Correct unauthorized work when safe. If progress
requires user input or external evidence, report 'blocked' and an 'out of scope'
or 'unverified' verdict. Never claim a review that did not run."""

FIELD = re.compile(
    r"^(Outcome|Evidence|Drift|Reason|Basis|Scope verdict|Scope evidence|Remaining|Blocker):"
    r"[ \t]*(\S[^\n]*)$", re.M
)
EMPTY = {"", "none", "n/a", "todo", "tbd", "unknown", "..."}


def turn_context():
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    try:
        instructions = (home / "AGENTS.md").read_text(encoding="utf-8")
    except FileNotFoundError:
        instructions = ""
    return {"hookSpecificOutput": {
        "hookEventName": "UserPromptSubmit",
        "additionalContext": (instructions + "\n\n" + TURN).strip(),
    }}


def stop(event):
    fields = dict(FIELD.findall(event.get("last_assistant_message") or ""))

    def value(key):
        return fields.get(key, "").strip().lower()

    def present(key):
        return value(key) not in EMPTY

    outcome = value("Outcome")
    drift = value("Drift")
    verdict = value("Scope verdict")
    scope_ok = drift == "none" and not verdict
    feedback = REVIEW
    if drift and drift != "none":
        feedback += "\n\n" + SCOPE
        reviewed = event.get("stop_hook_active") is True
        accepted = verdict == "in scope" or (
            outcome == "blocked" and verdict in {"out of scope", "unverified"}
        )
        scope_ok = reviewed and accepted and all(
            present(key) for key in ("Reason", "Basis", "Scope evidence")
        )
    complete = outcome == "complete" and not (present("Remaining") or present("Blocker"))
    blocked = outcome == "blocked" and present("Remaining") and present("Blocker")
    if present("Evidence") and scope_ok and (complete or blocked):
        return {}
    return {"decision": "block", "reason": feedback + "\n\n" + TURN}


if __name__ == "__main__":
    payload = json.load(sys.stdin)
    event_name = payload["hook_event_name"]
    if event_name == "UserPromptSubmit":
        print(json.dumps(turn_context()))
    elif event_name == "Stop":
        print(json.dumps(stop(payload)))
