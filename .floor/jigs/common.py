"""What the checks here share: GitHub, the private folder, and how to answer.

Only the first line of an answer is published, in a comment on the pull request. Whatever
helps to find something private belongs on the lines after it.
"""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

YES, NO, CANNOT_TELL = 0, 1, 2
CALL_SECONDS = 12
VARIABLES = {
    "FLOOR_REPO": (r"[\w-]+/(?!\.+$)[\w.-]+", "a GitHub repository, owner/name"),
    "FLOOR_PR": (r"[1-9][0-9]{0,9}", "a pull request number"),
    "FLOOR_HEAD": (r"[0-9a-f]{40}", "a full commit, 40 lowercase hex characters"),
}
ENVIRONMENT_HELP = """\
environment:
  FLOOR_REPO       the pull request's repository, owner/name
  FLOOR_PR         the pull request's number
  FLOOR_HEAD       the commit to judge, 40 lowercase hex characters
  IMCP_FLOOR_HOME  the private folder (default: ~/.local/state/imcp-floor)"""


class CannotTell(Exception):
    """Its message is the reason, and its first line is published."""


class Unreadable(CannotTell):
    """A part of the change is not readable for a program, but may be for a person."""


def answer(judge, help_text):
    """Run a check that takes no arguments, and leave with its answer."""
    if sys.argv[1:] == ["--help"]:
        finish(YES, help_text)
    if sys.argv[1:]:
        finish(CANNOT_TELL, "takes no arguments but --help")
    finish(*ask(judge))


def ask(judge, *arguments):
    try:
        return judge(*arguments)
    except CannotTell as error:
        return CANNOT_TELL, str(error)
    except KeyboardInterrupt:
        return CANNOT_TELL, "stopped"
    # Every key is written out in these checks, so its name gives nothing away.
    except KeyError as error:
        return CANNOT_TELL, f"the key {error} is missing in what was read"
    # Python would exit with 1 here, which is a no. Only the type is told, because the
    # message could quote something private.
    except Exception as error:  # noqa: BLE001
        return CANNOT_TELL, f"the check itself failed: {type(error).__name__}"


def finish(code, text):
    try:
        sys.stdout.buffer.write(f"{text}\n".encode())
        sys.stdout.flush()
    # Nobody got the reason. Leaving at once keeps Python from trying again.
    except Exception:  # noqa: BLE001
        os._exit(CANNOT_TELL)
    sys.exit(code)


def variable(name):
    pattern, what = VARIABLES[name]
    value = os.environ.get(name, "")
    if not re.fullmatch(pattern, value, re.ASCII):
        raise CannotTell(f"{name} is missing or not {what}; see --help")
    return value


def pull_request():
    """Return the pull request, if it is still at the commit to judge."""
    repo, number, head = map(variable, VARIABLES)
    pull = github(f"repos/{repo}/pulls/{number}")
    if pull["head"]["sha"] != head:
        raise CannotTell("the pull request has another commit than the one to judge")
    return pull


def ahead_of_original():
    """Return GitHub's comparison of the commit with the original project's main branch."""
    repo, head = variable("FLOOR_REPO"), variable("FLOOR_HEAD")
    original = github(f"repos/{repo}").get("parent")
    if not original:
        raise CannotTell(f"{repo} is not a fork, so there is no original project")
    name, branch = original["full_name"], original["default_branch"]
    return github(f"repos/{name}/compare/{branch}...{head}")


def github(path):
    _, answered = call("gh", "api", path)
    return json.loads(answered)


def call(*command, sent=b"", accepted=(0,), folder=None):
    """Return a program's exit code and output.

    It runs without the variables that could make it look at something else.
    """
    name = command[0]
    kept = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "GITLEAKS_"))}
    fixed = {"GIT_NO_REPLACE_OBJECTS": "1", "GH_PROMPT_DISABLED": "1"}
    try:
        done = subprocess.run(
            command,
            check=False,
            capture_output=True,
            cwd=folder,
            env={**kept, **fixed},
            input=sent,
            timeout=CALL_SECONDS,
        )
    except OSError as error:
        raise CannotTell(f"{name} cannot be run") from error
    except subprocess.TimeoutExpired as error:
        raise CannotTell(f"{name} gave no answer within {CALL_SECONDS} seconds") from error
    if done.returncode not in accepted:
        # Not published: what a program says can quote what it was given.
        print(f"{name}: {done.stderr.decode(errors='replace').strip()}", file=sys.stderr)
        raise CannotTell(f"{name} failed with exit code {done.returncode}; see stderr")
    return done.returncode, done.stdout


def private_folder():
    folder = os.environ.get("IMCP_FLOOR_HOME") or "~/.local/state/imcp-floor"
    path = Path(folder).expanduser()
    if not path.is_dir():
        raise CannotTell("this machine has no private folder with evidence; see --help")
    return path


def proof_of(head):
    """Return the tested commit and its proof record, or None if nothing was tested.

    The tested commit is an older one if the record of this one says that both give the
    same app.
    """
    record = read_record(head)
    if not record or "same_app_as" not in record:
        return record and (head, record)
    older, builds = record["same_app_as"], record["release_sha256"]
    if not is_hash(builds["older"]) or builds["older"] != builds["this"]:
        raise CannotTell("the release build is not shown to be the same as the tested one")
    tested = read_record(older) if re.fullmatch(r"[0-9a-f]{40}", older) else None
    if not tested or "same_app_as" in tested:
        raise CannotTell("the version said to give the same app was not tested itself")
    return older, tested


def read_record(commit):
    try:
        text = (proof_folder(commit) / "proof.json").read_text(encoding="utf-8")
        record = json.loads(text)
    except FileNotFoundError:
        return None
    except (OSError, ValueError) as error:
        raise CannotTell("the proof record cannot be read") from error
    if not isinstance(record, dict):
        raise CannotTell("the proof record is not a set of keys and values")
    return record


def proof_folder(commit):
    return private_folder() / "proof" / commit


def is_hash(text):
    return isinstance(text, str) and bool(re.fullmatch("[0-9a-f]{64}", text))


def tested_at(tested, head):
    """Return how to name the tested version in an answer about this one."""
    same = "" if tested == head else f", which gives the same app as {head[:7]}"
    return f"{tested[:7]}{same}"


def version_before(record, tested):
    """Return the commit that the change was compared with, if the record's builds count."""
    before, after = (record["builds"][side] for side in ("before", "after"))
    if after["commit"] != tested:
        raise CannotTell("the record is about another version than this one")
    start = ahead_of_original()["merge_base_commit"]["sha"]
    if before["commit"] != start:
        raise CannotTell(f"the app before was not {start[:7]}, where the change starts")
    for build in (before, after):
        hashes = build["sha256"]
        named = isinstance(hashes, dict) and bool(hashes)
        if not named or not all(map(is_hash, hashes.values())):
            raise CannotTell("a build in the record has no usable SHA-256 for its programs")
        if build["hashed_before_run"] is not True:
            raise CannotTell("nothing recorded at the time ties the app to its commit")
    if before["sha256"].keys() != after["sha256"].keys():
        raise CannotTell("the two builds were not hashed over the same programs")
    if before["sha256"] == after["sha256"]:
        raise CannotTell("the hashed programs are the same before and after")
    return start
