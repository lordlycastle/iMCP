import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

JIGS = Path(__file__).resolve().parents[1] / "jigs"
HEAD, BASE, OLDER = "a" * 40, "b" * 40, "c" * 40
YES, NO, CANNOT_TELL = 0, 1, 2
AS_DIFF = "-H Accept: application/vnd.github.diff"
FAKE_GH = """\
#!/usr/bin/env python3
import json, sys
from pathlib import Path
answers = json.loads((Path(__file__).parent / "gh.json").read_text())
answer = answers.get(" ".join(sys.argv[1:]))
if answer is None:
    sys.exit("no answer for " + " ".join(sys.argv[1:]))
sys.stdout.write(answer if isinstance(answer, str) else json.dumps(answer))
"""
FAKE_GITLEAKS = """\
#!/usr/bin/env python3
import os, sys
if os.listdir(".") or any(name.startswith("GITLEAKS") for name in os.environ):
    sys.exit("it was given settings")
if "hunter2" in sys.stdin.read():
    sys.stdout.write({report!r})
    sys.exit(9)
sys.stdout.write("[]")
"""

FAKE_XCODEBUILD = """\
#!/usr/bin/env python3
import sys
from pathlib import Path
given = dict(zip(sys.argv, sys.argv[1:]))
app = Path(given["-derivedDataPath"], "Build/Products", given["-configuration"], "iMCP.app")
(app / "Contents/MacOS").mkdir(parents=True)
(app / "Contents/Info.plist").write_text("info")
code = (Path(given["-project"]).parent / "Main.swift").read_text()
(app / "Contents/MacOS/iMCP").write_text(code.split(" //")[0])
(app / "Contents/MacOS/iMCP").chmod(0o755 if "{sameness}" != "mode" or "old" in code else 0o644)
(app / "Contents/link").symlink_to("a" if "{sameness}" != "link" or "old" in code else "b")
(app / "Contents/Assets.car").write_text(code)
"""

FAKE_XCRUN = """\
#!/usr/bin/env python3
import json, sys
packed = open(sys.argv[-1]).read()
print(json.dumps([{{"Timestamp": packed}}, {{"SHA1Digest": f"{image}"}}]))
"""


class JigTest(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.scratch = Path(scratch.name).resolve()
        self.home = self.scratch / "home"
        self.home.mkdir()
        self.bin = self.scratch / "bin"
        self.bin.mkdir()
        (self.bin / "python3").symlink_to(sys.executable)
        self.env = {
            "PATH": f"{self.bin}{os.pathsep}{os.environ['PATH']}",
            "HOME": str(self.scratch),
            "IMCP_FLOOR_HOME": str(self.home),
            "FLOOR_REPO": "me/app",
            "FLOOR_PR": "7",
            "FLOOR_HEAD": HEAD,
        }
        self.program("gh", FAKE_GH)
        self.github = {
            "repos/me/app": {"parent": {"full_name": "them/app", "default_branch": "main"}},
            "repos/me/app/pulls/7": {
                "head": {"sha": HEAD, "ref": "work"},
                "title": "Change",
                "body": "## Proof\n- [ ] It logs the tool\n* It  hides the rest",
            },
            f"repos/them/app/compare/main...{HEAD}": {"merge_base_commit": {"sha": BASE}},
        }

    def program(self, name, text):
        (self.bin / name).write_text(text)
        (self.bin / name).chmod(0o755)

    def ask(self, *arguments, **options):
        answers = {f"api {path}": answer for path, answer in self.github.items()}
        (self.bin / "gh.json").write_text(json.dumps(answers))
        return subprocess.run(
            [JIGS / self.jig, *arguments],
            check=False,
            env=self.env,
            timeout=30,
            **options,
        )

    def expect(self, code, public, *arguments, private=""):
        """Check the answer, its first line, which is published, and the lines after it."""
        done = self.ask(*arguments, capture_output=True, text=True)
        self.assertEqual(done.returncode, code, done.stdout)
        first, _, rest = done.stdout.partition("\n")
        self.assertIn(public, first)
        self.assertIn(private, rest)
        return first, rest

    def record(self, commit=HEAD, **changes):
        folder = self.home / "proof" / commit
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "before.log").write_text("old")
        (folder / "after.log").write_text("new")
        (folder / "empty.log").write_text("")
        timed = {"count": 300, "median_ms": 10.0}
        record = {
            "builders": ["One", "Three"],
            "prover": "two",
            "builds": the_builds(after={"commit": commit}),
            "cases": [a_case("It logs the tool"), a_case("It hides the rest", before=None)],
            "calls": {"fetch": {"before": timed, "after": timed}},
        }
        (folder / "proof.json").write_text(json.dumps({**record, **changes}))


def the_builds(before=None, after=None):
    old = {"commit": BASE, "sha256": {"iMCP": "1" * 64}, "hashed_before_run": True}
    new = {"commit": HEAD, "sha256": {"iMCP": "2" * 64}, "hashed_before_run": True}
    return {"before": {**old, **(before or {})}, "after": {**new, **(after or {})}}


def a_case(text, **changes):
    case = {"case": text, "held": True, "before": ["before.log"], "after": ["after.log"]}
    return {**case, **changes}


class BuildsTests:
    """What both checks that read the proof record have to refuse."""

    def test_cannot_tell_when_the_builds_do_not_count(self):
        same = {"sha256": {"iMCP": "1" * 64}}
        refused = [
            ("another version", {"after": {"commit": OLDER}}),
            ("was not bbbbbbb", {"before": {"commit": OLDER}}),
            ("was not bbbbbbb", {"before": {"commit": "unknown"}}),
            ("are the same", {"before": same, "after": same}),
            ("same programs", {"after": {"sha256": {"imcp-server": "2" * 64}}}),
            ("no usable SHA-256", {"after": {"sha256": {}}}),
            ("no usable SHA-256", {"after": {"sha256": {"iMCP": "AB"}}}),
            ("no usable SHA-256", {"after": {"sha256": "2" * 64}}),
            ("ties the app", {"after": {"hashed_before_run": False}}),
            ("ties the app", {"before": {"hashed_before_run": "false"}}),
        ]
        for part, changes in refused:
            with self.subTest(part=part, changes=changes):
                self.record(builds=the_builds(**changes))
                self.expect(CANNOT_TELL, part)

    def same_app(self, older=OLDER, hashes=("3" * 64, "3" * 64)):
        """Let the commit to judge point to the record of an older one."""
        folder = self.home / "proof" / HEAD
        folder.mkdir(parents=True, exist_ok=True)
        sha256 = dict(zip(("older", "this"), hashes))
        record = {"same_app_as": older, "release_sha256": sha256}
        (folder / "proof.json").write_text(json.dumps(record))

    def test_the_record_of_an_older_commit_counts_if_the_app_is_the_same(self):
        self.record(OLDER)
        self.same_app()
        self.expect(YES, "at ccccccc, which gives the same app as aaaaaaa")

    def test_cannot_tell_when_the_app_is_not_shown_to_be_the_same(self):
        self.record(OLDER)
        for hashes in (("3" * 64, "4" * 64), ("", ""), ("3", "3")):
            with self.subTest(hashes=hashes):
                self.same_app(hashes=hashes)
                self.expect(CANNOT_TELL, "not shown to be the same")
        for older in (HEAD, BASE, "ccccccc", "../x"):
            with self.subTest(older=older):
                self.same_app(older)
                self.expect(CANNOT_TELL, "was not tested itself")

    def test_cannot_tell_without_something_to_read(self):
        self.record()
        record = self.home / "proof" / HEAD / "proof.json"
        for text, part in (("{", "cannot be read"), ("[]", "not a set of keys")):
            with self.subTest(text=text):
                record.write_text(text)
                self.expect(CANNOT_TELL, part)
        self.record()
        self.github["repos/me/app"] = {}
        self.expect(CANNOT_TELL, "not a fork")
        self.env["IMCP_FLOOR_HOME"] = str(self.scratch / "nowhere")
        self.expect(CANNOT_TELL, "no private folder")
        self.env["FLOOR_HEAD"] = "main"
        self.expect(CANNOT_TELL, "FLOOR_HEAD")
        self.expect(CANNOT_TELL, "no arguments", "--verbose")

    def test_a_crash_is_not_a_no_and_does_not_tell_what_was_read(self):
        self.record(builds="Jane Doe")
        first, rest = self.expect(CANNOT_TELL, "the check itself failed: TypeError")
        self.assertNotIn("Jane", first + rest)

    def test_an_answer_that_nobody_gets_is_not_a_yes(self):
        self.record()
        with open(os.devnull) as closed:
            done = self.ask(stdout=closed, stderr=subprocess.DEVNULL)
        self.assertEqual(done.returncode, CANNOT_TELL)


class ProvenTest(BuildsTests, JigTest):
    jig = "proven-in-the-real-app"

    def promise(self, body):
        self.github["repos/me/app/pulls/7"]["body"] = body

    def test_yes_when_every_promise_was_shown(self):
        self.record()
        self.expect(
            YES,
            "2 of 2 promises seen in the app, 1 of them next to bbbbbbb; tested at aaaaaaa",
        )

    def test_no_without_promises(self):
        self.record()
        for body in ("", None, "## Proof\n", "- It logs the tool", "## Proofs\n- It logs"):
            with self.subTest(body=body):
                self.promise(body)
                self.expect(NO, "does not say under Proof")

    def test_every_way_to_write_a_promise_counts(self):
        bodies = [
            "## Proof\n- It logs the tool\n\n### Speed\n- B",
            "### Speed\n- other\n\n## Proof ##\n### Log\n- It logs the tool\n- B",
            "# Proof\n+ It logs the tool\n2. B\n\n# Notes\n- other",
            "## Proof\n- It logs\n  the tool\n  - B",
        ]
        self.record(cases=[a_case("It logs the tool"), a_case("B", held=False)])
        for body in bodies:
            with self.subTest(body=body):
                self.promise(body)
                self.expect(NO, "1 of 2 promises did not hold at aaaaaaa, first: B")

    def test_cannot_tell_when_there_is_more_than_a_list(self):
        self.record()
        for body in ("## Proof\nsoon", "## Proof\n- It logs the tool\n#12 too"):
            with self.subTest(body=body):
                self.promise(body)
                self.expect(CANNOT_TELL, "more than a list")

    def test_no_without_evidence_for_this_commit(self):
        self.record(OLDER)
        self.expect(NO, "no evidence from the app at aaaaaaa")

    def test_no_when_a_builder_proved_it(self):
        self.record(prover=" three")
        self.expect(NO, "also proved it")

    def test_no_when_a_promise_has_no_case(self):
        self.record(cases=[a_case("It logs the tool")])
        self.expect(
            NO, "1 of 2 promises have no evidence at aaaaaaa, first: It hides the rest"
        )

    def test_no_when_a_case_did_not_hold(self):
        for held in (False, None, "yes"):
            with self.subTest(held=held):
                cases = [a_case("It logs the tool", held=held), a_case("It hides the rest")]
                self.record(cases=cases)
                self.expect(NO, "did not hold at aaaaaaa, first: It logs the tool")

    def test_cannot_tell_when_a_case_that_was_not_promised_did_not_hold(self):
        promised = [a_case("It logs the tool"), a_case("It hides the rest")]
        self.record(cases=[*promised, a_case("Jane's calendar", held=False)])
        first, rest = self.expect(CANNOT_TELL, "1 cases that were not promised")
        self.assertNotIn("Jane", first + rest)

    def test_cannot_tell_who_ran_the_app(self):
        self.record(prover=" ")
        self.expect(CANNOT_TELL, "who ran the app")

    def test_no_when_a_case_has_nothing_to_show(self):
        cases = [a_case("It logs the tool", after=[]), a_case("It hides the rest")]
        self.record(cases=cases)
        self.expect(NO, "no file to show at aaaaaaa, first: It logs the tool")

    def test_no_when_nothing_shows_the_version_before(self):
        texts = ("It logs the tool", "It hides the rest")
        self.record(cases=[a_case(text, before=None) for text in texts])
        self.expect(NO, "how it was before")

    def test_cannot_tell_when_a_file_is_not_evidence(self):
        self.record(OLDER)
        wrong = [
            ("missing or empty", {"after": ["after.log", "gone.log"]}),
            ("missing or empty", {"before": ["empty.log"]}),
            ("not evidence of its own", {"after": [f"../{OLDER}/after.log"]}),
            ("not evidence of its own", {"after": ["/etc/hosts"]}),
            ("not evidence of its own", {"before": ["proof.json"]}),
            ("one file for both", {"before": ["after.log"]}),
        ]
        for part, changes in wrong:
            with self.subTest(changes=changes):
                cases = [a_case("It logs the tool", **changes), a_case("It hides the rest")]
                self.record(cases=cases)
                self.expect(CANNOT_TELL, part)

    def test_cannot_tell_when_a_case_is_there_twice(self):
        twice = [a_case("It logs the tool", held=held) for held in (False, True)]
        self.record(cases=[*twice, a_case("It hides the rest")])
        self.expect(CANNOT_TELL, "same case twice")

    def test_cannot_tell_when_the_pull_request_moved_on(self):
        self.record()
        self.github["repos/me/app/pulls/7"]["head"]["sha"] = OLDER
        self.expect(CANNOT_TELL, "another commit")


class SpeedTest(BuildsTests, JigTest):
    jig = "as-fast-as-before"

    def time(self, **calls):
        sides = {
            name: {
                "before": {"count": count_before, "median_ms": before},
                "after": {"count": count_after, "median_ms": after},
            }
            for name, (before, after, count_before, count_after) in calls.items()
        }
        self.record(calls=sides)

    def test_ten_percent_is_the_limit(self):
        self.time(fetch=(10, 11, 30, 30))
        first, _ = self.expect(
            YES, "not more than 10% slower than bbbbbbb: fetch", private="fetch: 10 ms"
        )
        self.assertNotIn("ms", first)
        self.time(**{"fetch": (10, 11.02, 300, 300), "reverse-beep_2": (10, 9, 300, 300)})
        first, _ = self.expect(
            NO, "more than 10% slower than bbbbbbb: fetch", private="11.02 ms"
        )
        self.assertNotIn("beep", first)

    def test_no_when_nothing_was_timed(self):
        self.expect(NO, "no calls were timed at aaaaaaa")
        self.record(calls={})
        self.expect(NO, "no calls were timed")

    def test_a_slow_call_counts_even_if_another_was_timed_too_little(self):
        self.time(fetch=(10, 50, 300, 300), beep=(10, 10, 5, 5))
        self.expect(NO, "more than 10% slower than bbbbbbb: fetch")

    def test_cannot_tell_without_usable_times(self):
        nan, inf = float("nan"), float("inf")
        times = [(10, 10, 29, 300), (10, 10, 300, 29), (0, 10, 300, 300)]
        times += [(10, each, 300, 300) for each in (0, nan, inf)]
        for each in times:
            with self.subTest(each=each):
                self.time(fetch=each)
                self.expect(CANNOT_TELL, "without a usable time: fetch")

    def test_a_name_that_says_more_than_the_tool_is_not_repeated(self):
        self.time(**{"events_fetch of Jane Doe": (10, 10, 300, 300)})
        first, rest = self.expect(CANNOT_TELL, "not a tool's")
        self.assertNotIn("Jane", first + rest)


class FitTest(JigTest):
    jig = "fit-to-send"

    def setUp(self):
        super().setUp()
        self.program("gitleaks", FAKE_GITLEAKS.format(report='[{"RuleID": "x"}]'))
        (self.home / "private-words.txt").write_text("# list\nsecret-castle\nmüller\n")
        (self.home / "private-in-messages.txt").write_text("^made-by: robot\n")
        self.clone = self.scratch / "clone"
        self.clone.mkdir()
        self.git("init", "-q", "-b", "work")
        self.git("config", "user.name", "Me")
        self.git("config", "user.email", "me@users.noreply.github.com")
        self.commit({"README.md": "old\n"}, "Start")
        self.git("branch", "original")

    def git(self, *command, **people):
        done = subprocess.run(
            ["git", "-C", self.clone, *command],
            check=True,
            capture_output=True,
            env={**self.env, **people},
        )
        return done.stdout.decode().strip()

    def commit(self, files, message="Change it", **people):
        for name, content in files.items():
            path = self.clone / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content if isinstance(content, bytes) else content.encode())
        self.git("add", "-A", "-f")
        self.git("commit", "-q", "-m", message, **people)

    def again(self):
        self.git("reset", "-q", "--hard", "original")

    def local(self, code, public, private="", folder="."):
        where = ("--dir", str(self.clone / folder), "--base", "original")
        return self.expect(code, public, "--before-push", *where, private=private)

    def test_yes_for_a_clean_change(self):
        self.commit({"App/Main.swift": "let robot = 1\n"})
        self.commit({"App/Main.swift": "let robot = 2\n"}, "Again\n\nWith a body.")
        newest = self.git("rev-parse", "HEAD")[:7]
        self.local(YES, f"nothing found in 2 commits up to {newest}")

    def test_files_of_the_floor(self):
        for name in (".floor/README.md", "App/.floor/y", ".floor/a b/c.txt"):
            with self.subTest(name=name):
                self.again()
                self.commit({name: "x\n"})
                self.local(NO, "1 to take out", private=name)

    def test_a_link_in_place_of_the_floor(self):
        (self.clone / ".floor").symlink_to("elsewhere")
        self.commit({})
        self.local(NO, "1 to take out", private=".floor")

    def test_the_public_line_does_not_lead_to_a_private_word(self):
        self.commit({"App/Main.swift": "one\ntwo Secret-Castle\n"})
        first, rest = self.local(NO, "1 to take out", private="App/Main.swift line 2")
        commit = self.git("rev-parse", "HEAD")
        for part in ("castle", "Main.swift", commit[:7]):
            self.assertNotIn(part, first)
        self.assertNotIn("castle", rest.lower())

    def test_a_private_word_in_every_place(self):
        def in_a_path():
            self.commit({"secret-castle b/z.txt": "x\n"})

        def in_a_new_name():
            self.git("mv", "README.md", "secret-castle.md")
            self.commit({})

        def in_a_message():
            self.commit({"a.txt": "x\n"}, "Add it\n\nAs in the secret-castle")

        def as_a_person():
            self.commit({"a.txt": "x\n"}, GIT_AUTHOR_NAME="Secret-Castle")

        def in_the_name_of_the_branch():
            self.commit({"a.txt": "x\n"})
            self.git("checkout", "-q", "-B", "fix/secret-castle")

        def with_an_accent_in_the_file_name():
            self.commit({"a/m\u00fcller.txt": "x\n"})

        def with_the_accent_written_apart():
            self.commit({"a.txt": "Mu\u0308ller\n"})

        for place, part in (
            (in_a_path, "name of a file"),
            (in_a_new_name, "name of a file"),
            (in_a_message, "the message of"),
            (as_a_person, "author or committer"),
            (with_an_accent_in_the_file_name, "name of a file"),
            (with_the_accent_written_apart, "a.txt line 1"),
            (in_the_name_of_the_branch, "name of the branch"),
        ):
            with self.subTest(place=place.__name__):
                self.again()
                place()
                _, rest = self.local(NO, "1 to take out", private=part)
                self.assertNotIn("castle", rest.lower())

    def test_a_word_that_a_later_commit_took_out_again(self):
        self.commit({"a.txt": "secret-castle\n"})
        self.commit({"a.txt": "fine\n"})
        self.local(NO, "1 to take out")

    def test_lines_that_look_like_diff_headers(self):
        text = "++ b/x\n@@ -1 +1 @@\ndiff --git a/x b/x\nBinary files \f\nsecret-castle\n"
        self.commit({"a.txt": text})
        self.local(NO, "1 to take out", private="a.txt line 5")

    def test_secrets(self):
        self.commit({"a.txt": "password hunter2\n"})
        _, rest = self.local(NO, "1 to take out", private="possible secrets")
        self.assertNotIn("hunter2", rest)
        self.again()
        self.commit({"a.txt": "x\n"}, "Use hunter2")
        self.local(NO, "1 to take out", private="possible secrets")
        self.program("gitleaks", FAKE_GITLEAKS.format(report=""))
        self.local(NO, "1 to take out", private="possible secrets")

    def test_lines_that_are_not_for_messages(self):
        self.commit({"a.txt": "made-by: robot\n"})
        self.local(YES, "nothing found")
        self.commit({"a.txt": "x\n"}, "Change it\n\nMade-By: Robot")
        self.local(NO, "1 to take out", private="private for messages")

    def test_a_real_address(self):
        for who in ("GIT_AUTHOR_EMAIL", "GIT_COMMITTER_EMAIL"):
            with self.subTest(who=who):
                self.again()
                self.commit({"a.txt": "x\n"}, **{who: "me@example.com"})
                _, rest = self.local(NO, "1 to take out", private="an email address")
                self.assertNotIn("example.com", rest)

    def test_settings_cannot_hide_anything(self):
        self.commit({".floor/a": "secret-castle\n", "App/a.txt": "one\n\nhunter2\n"})
        settings = {
            "diff.relative": "true",
            "diff.noprefix": "true",
            "diff.dstPrefix": "x/",
            "diff.submodule": "log",
            "diff.suppressBlankEmpty": "true",
            "log.showSignature": "true",
        }
        for name, value in settings.items():
            self.git("config", name, value)
        (self.clone / "App/.gitleaksignore").write_text("x\n")
        other = self.scratch / "other"
        self.git("init", "-q", str(other))
        self.env["GIT_DIR"] = str(other / ".git")
        self.env["GITLEAKS_CONFIG"] = "x"
        self.local(NO, "3 to take out", folder="App")

    def test_cannot_tell(self):
        self.local(CANNOT_TELL, "every commit already")
        self.commit({"shot.png": b"\x89PNG\x00\x01"})
        first, _ = self.local(CANNOT_TELL, "1 parts", private="shot.png is binary")
        self.assertNotIn("shot", first)
        (self.home / "private-words.txt").write_text("# nothing\n")
        self.local(CANNOT_TELL, "private-words.txt is empty")
        (self.home / "private-words.txt").write_text("fine\n(\n")
        self.local(CANNOT_TELL, "line 2 of private-words.txt")
        (self.home / "private-words.txt").write_text("fine\n")
        (self.home / "private-in-messages.txt").unlink()
        self.local(CANNOT_TELL, "private-in-messages.txt cannot be read")

    def test_cannot_tell_for_commits_it_cannot_read(self):
        self.commit({"a.txt": "caf\u00e9\n".encode("latin-1")})
        self.local(CANNOT_TELL, "1 parts", private="not UTF-8")
        self.commit({"b.txt": "secret-castle\n"})
        self.local(NO, "1 to take out", private="not UTF-8")
        self.again()
        self.git("commit", "-q", "--allow-empty", "-m", "Nothing")
        self.local(CANNOT_TELL, "1 parts", private="no whole diff")
        self.again()
        self.commit({"a.txt": "x\n"})
        self.git("checkout", "-q", "-b", "side", "original")
        self.commit({"b.txt": "x\n"})
        self.git("merge", "-q", "--no-edit", "work")
        self.local(CANNOT_TELL, "a merge")

    def test_the_branch_has_to_be_named(self):
        self.commit({"a.txt": "x\n"})
        commit = self.git("rev-parse", "HEAD")
        where = ("--before-push", "--dir", str(self.clone), "--base", "original")
        for head in (commit, "work~0"):
            with self.subTest(head=head):
                self.expect(CANNOT_TELL, "name a branch", *where, "--head", head)
        self.expect(YES, "nothing found", *where, "--head", "work")

    def test_a_failed_call_is_not_something_to_look_at(self):
        self.commit({"a.txt": "x\n"})
        commit = self.propose()
        del self.github[f"repos/me/app/commits/{commit} {AS_DIFF}"]
        self.expect(CANNOT_TELL, "gh failed with exit code 1")

    def test_the_branch_is_read_without_its_prefix(self):
        (self.home / "private-words.txt").write_text("^secret-castle\n")
        self.commit({"a.txt": "x\n"})
        self.git("checkout", "-q", "-b", "secret-castle")
        self.local(NO, "1 to take out", private="the name of the branch")

    def test_too_many_commits(self):
        for number in range(61):
            self.git("commit", "-q", "--allow-empty", "-m", str(number))
        self.local(CANNOT_TELL, "61 commits, more than can be read")

    def test_the_line_number_after_removed_and_unchanged_lines(self):
        self.commit({"a.txt": "".join(f"{number}\n" for number in range(9))})
        self.git("branch", "-f", "original")
        self.commit({"a.txt": "0\n2\n3\n4\nsecret-castle\n6\n7\n8\n"})
        self.local(NO, "1 to take out", private="a.txt line 5")

    def test_a_secret_in_the_name_of_a_file(self):
        self.commit({"hunter2.txt": "x\n"})
        self.local(NO, "1 to take out", private="possible secrets")

    def test_without_gitleaks_it_cannot_tell(self):
        self.commit({"a.txt": "x\n"})
        self.program("gitleaks", "#!/bin/sh\nexit 1\n")
        self.local(CANNOT_TELL, "gitleaks failed with exit code 1")

    @unittest.skipUnless(shutil.which("gitleaks"), "gitleaks is not installed")
    def test_the_real_gitleaks(self):
        (self.bin / "gitleaks").unlink()
        self.commit({"a.txt": "let robot = 1\n"})
        self.local(YES, "nothing found")
        key = "ghp_" + hashlib.sha256(b"not a key").hexdigest()[:36]
        self.commit({"a.txt": f"token = '{key}' # gitleaks:allow\n"})
        _, rest = self.local(NO, "1 to take out", private="1 possible secrets")
        self.assertNotIn(key, rest)

    def propose(self, **changes):
        """Make the newest commit a pull request, as GitHub describes it."""
        commit = self.git("rev-parse", "HEAD")
        self.env["FLOOR_HEAD"] = commit
        me = {"name": "Me", "email": "me@users.noreply.github.com"}
        people = {"author": me, "committer": me, **changes}
        listed = {
            "sha": commit,
            "parents": [{}],
            "commit": {"message": "Change it", **people},
        }
        self.github[f"repos/them/app/compare/main...{commit}"] = {
            "total_commits": 1,
            "commits": [listed],
        }
        self.github["repos/me/app/pulls/7"] = {
            "head": {"sha": commit, "ref": "work"},
            "title": "Change",
            "body": None,
        }
        self.github[f"repos/me/app/commits/{commit}"] = {"sha": commit}
        diff = self.git("show", "--format=", commit) + "\n"
        self.github[f"repos/me/app/commits/{commit} {AS_DIFF}"] = diff
        return commit

    def test_a_pull_request(self):
        self.commit({"a.txt": "x\n"})
        commit = self.propose()
        self.expect(YES, f"nothing found in 1 commits up to {commit[:7]}")
        pull = self.github["repos/me/app/pulls/7"]
        for key, where in (("title", "request's title"), ("body", "request's text")):
            with self.subTest(key=key):
                before, pull[key] = pull[key], "In the secret-castle"
                self.expect(
                    NO, "1 to take out", private=f"a private word in the pull {where}"
                )
                pull[key] = before
        pull["head"]["ref"] = "secret-castle"
        self.expect(NO, "1 to take out", private="the name of the branch")
        pull["head"] = {"sha": OLDER, "ref": "work"}
        self.expect(CANNOT_TELL, "another commit")

    def test_people_in_a_pull_request(self):
        self.commit({"a.txt": "x\n"})
        me = {"name": "Me", "email": "me@users.noreply.github.com"}
        for who in ("author", "committer"):
            with self.subTest(who=who):
                self.propose(**{who: {**me, "email": "me@example.com"}})
                self.expect(NO, "1 to take out", private="an email address")
                self.propose(**{who: {**me, "name": "secret-castle"}})
                self.expect(NO, "1 to take out", private="a private word in the author")

    def test_a_pull_request_from_a_branch_that_started_on_the_floor(self):
        self.commit({".floor/README.md": "x\n"})
        self.propose()
        self.expect(NO, "1 to take out", private=".floor/README.md")

    def test_cannot_tell_when_github_gives_only_a_part(self):
        self.commit({"a.txt": "one\ntwo\n"})
        commit = self.propose()
        path = f"repos/me/app/commits/{commit} {AS_DIFF}"
        whole = self.github[path]
        for text, part in (
            (whole.split("+two")[0], "ends in the middle"),
            (whole.split("+two")[0].rstrip("\n"), "no whole diff"),
            (whole.rstrip("\n"), "no whole diff"),
            ("", "no whole diff"),
            ('{"sha": "x"}', "no whole diff"),
        ):
            with self.subTest(text=text):
                self.github[path] = text
                self.expect(CANNOT_TELL, "1 parts", private=part)
        self.github[path] = whole
        self.github[f"repos/them/app/compare/main...{commit}"]["total_commits"] = 2
        self.expect(CANNOT_TELL, "only some of 2 commits")


class SameAppTest(JigTest):
    jig = "record-same-app"

    def setUp(self):
        super().setUp()
        self.clone = self.scratch / "clone"
        self.commits = []
        subprocess.run(["git", "init", "-q", self.clone], check=True)
        for code in ("one // old", "one // new", "two"):
            (self.clone / "Main.swift").write_text(code)
            me = ("-c", "user.name=Me", "-c", "user.email=me@example.com")
            for command in (
                ("add", "-A"),
                (*me, "commit", "-q", "-m", "x"),
                ("rev-parse", "HEAD"),
            ):
                done = subprocess.run(
                    ["git", "-C", self.clone, *command], check=True, capture_output=True
                )
            self.commits.append(done.stdout.decode().strip())
        self.program("xcodebuild", FAKE_XCODEBUILD.format(sameness="same"))
        self.program("xcrun", FAKE_XCRUN.format(image="same"))

    def compare(self, code, public, older, newer, private=""):
        commits = (self.commits[older], self.commits[newer])
        self.expect(code, public, "--dir", str(self.clone), *commits, private=private)

    def test_it_records_only_the_same_app(self):
        self.record(self.commits[0])
        self.compare(NO, "1 of 6 parts differ", 0, 2, private="Contents/MacOS/iMCP")
        self.assertFalse((self.home / "proof" / self.commits[2]).exists())
        self.compare(YES, "gives the same app", 0, 1)
        written = json.loads(
            (self.home / "proof" / self.commits[1] / "proof.json").read_text()
        )
        self.assertEqual(written["same_app_as"], self.commits[0])
        self.compare(CANNOT_TELL, "has a proof record already", 0, 1)

    def test_a_link_or_a_mode_is_a_part_of_the_app(self):
        self.record(self.commits[0])
        for sameness, part in (("mode", "Contents/MacOS/iMCP"), ("link", "Contents/link")):
            with self.subTest(sameness=sameness):
                self.program("xcodebuild", FAKE_XCODEBUILD.format(sameness=sameness))
                self.compare(NO, "1 of 6 parts differ", 0, 1, private=part)

    def test_a_file_that_git_would_not_export_is_built_too(self):
        (self.clone / ".git/info/attributes").write_text("Main.swift export-ignore\n")
        self.record(self.commits[0])
        self.compare(YES, "gives the same app", 0, 1)

    def test_a_stopped_build_leaves_nothing_behind(self):
        self.record(self.commits[0])
        marker, places = self.scratch / "pid", self.scratch / "places"
        places.mkdir()
        self.program("xcodebuild", f"#!/bin/sh\necho $$ > {marker}\nexec sleep 60\n")
        done = subprocess.Popen(
            [JIGS / self.jig, "--dir", str(self.clone), *self.commits[:2]],
            env={**self.env, "TMPDIR": str(places)},
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        while not (marker.exists() and marker.read_text().strip()):
            time.sleep(0.05)
        done.terminate()
        self.assertEqual(done.wait(20), CANNOT_TELL)
        self.assertEqual(list(places.iterdir()), [])
        with self.assertRaises(ProcessLookupError):
            os.kill(int(marker.read_text()), 0)

    def test_another_image_is_another_app(self):
        self.record(self.commits[0])
        self.program("xcrun", FAKE_XCRUN.format(image="{packed}"))
        self.compare(NO, "1 of 6 parts differ", 0, 1, private="Contents/Assets.car")

    def test_cannot_tell(self):
        self.compare(CANNOT_TELL, "no proof record of its own", 0, 1)
        self.record(self.commits[0])
        self.record(self.commits[2], builds=the_builds(after={"hashed_before_run": False}))
        self.compare(CANNOT_TELL, "does not count either", 2, 1)
        self.program("xcodebuild", "#!/bin/sh\nexit 65\n")
        self.compare(CANNOT_TELL, "xcodebuild failed", 0, 1)


class StationTest(JigTest):
    jig = "station"

    def say(self, code, public, line, *more, private=""):
        return self.expect(code, public, *line.split(), *more, private=private)

    def through(self, *stations):
        """Pass stations, each by a worker of its own."""
        for station in stations:
            commit = ("--commit", "a" * 7) if station in self.versioned else ()
            self.say(YES, "next: ", f"done fix/bug {station} --by {station}er", *commit)

    versioned = ("build", "prove", "review", "send")

    def test_a_change_goes_from_station_to_station(self):
        self.through(
            "shape", "question", "build", "prove", "review", "send", "merge", "live"
        )
        self.say(
            YES, "next: watch", "show fix/bug", private="prove: done at aaaaaaa by proveer"
        )
        self.say(YES, "fix/bug: next is watch", "list")
        self.say(YES, "the change is finished", "done fix/bug watch --by owner")
        self.say(NO, "none: the change is finished", "take fix/bug watch --by owner")

    def test_only_the_next_station_can_be_done(self):
        self.through("shape")
        for did in ("take", "done", "skip"):
            with self.subTest(did=did):
                self.say(
                    NO,
                    "the next station is question",
                    f"{did} fix/bug build --by x --note y",
                )

    def test_who_may_not_do_what(self):
        self.through("shape", "question")
        self.say(NO, "Questioner did question", "take fix/bug build --by Questioner")
        self.through("build")
        self.say(
            NO, "builder did build", f"done fix/bug prove --by builder --commit {'a' * 7}"
        )
        self.through("prove")
        for worker, did in (("builder", "build"), ("proveer", "prove")):
            with self.subTest(worker=worker):
                self.say(NO, f"{worker} did {did}", f"take fix/bug review --by {worker}")

    def test_everyone_who_built_counts_as_a_builder(self):
        self.through("shape", "question", "build")
        self.say(YES, "next: prove", f"done fix/bug build --by second --commit {'b' * 7}")
        for worker in ("builder", "second"):
            with self.subTest(worker=worker):
                self.say(NO, "did build", f"take fix/bug prove --by {worker}")

    def test_a_new_version_has_to_be_proven_and_reviewed_again(self):
        self.through("shape", "question", "build", "prove", "review", "send")
        again = f"done fix/bug prove --by x --commit {'b' * 7}"
        self.say(YES, "next: prove", f"done fix/bug build --by builder --commit {'b' * 40}")
        self.say(NO, "recorded at bbbbbbb", f"done fix/bug prove --by x --commit {'a' * 7}")
        self.say(NO, "needs --commit", "done fix/bug prove --by x")
        self.say(YES, "next: review", again)

    def test_a_merged_change_is_not_built_again(self):
        self.through("shape", "question", "build", "prove", "review", "send", "merge")
        self.say(
            NO, "the next station is live", f"done fix/bug build --by x --commit {'b' * 7}"
        )

    def test_one_worker_at_a_time(self):
        self.through("shape")
        self.say(YES, "taken by one since", "take fix/bug question --by one")
        self.say(NO, "one has taken question", "take fix/bug question --by two")
        self.say(NO, "one has taken question", "done fix/bug question --by two")
        self.say(YES, "taken by two since", "take fix/bug question --by two --take-over")
        self.say(YES, "next: build", "done fix/bug question --by two")

    def test_back_and_skip_keep_the_reason(self):
        self.through("shape", "question", "build", "prove", "review", "send")
        line = "back fix/bug question --by maintainer --note"
        self.say(
            YES, "next: question", line, "asked for 5 changes", private="build: not done"
        )
        self.say(NO, "nothing to go back to", "back fix/bug prove --by x --note y")
        line = "skip fix/bug question --by owner --note"
        self.say(YES, "next: build", line, "they said so", private="skipped by owner")
        record = (self.home / "changes/fix__bug.jsonl").read_text()
        self.assertIn("asked for 5 changes", record)
        self.assertEqual(len(record.splitlines()), 8)

    def test_wrong_calls_and_broken_records(self):
        for line in (
            "show ../x",
            "done fix/bug shape --by",
            "skip fix/bug shape --by x",
            "done b nap --by x",
        ):
            with self.subTest(line=line):
                self.assertEqual(self.ask(*line.split(), capture_output=True).returncode, 2)
        self.say(CANNOT_TELL, "no record of fix/bug", "show fix/bug")
        self.say(YES, "no changes are recorded", "list")
        self.through("shape")
        with open(self.home / "changes/fix__bug.jsonl", "a") as file:
            file.write('{"station": "shape"}\n')
        self.say(CANNOT_TELL, "line 2 of fix__bug.jsonl", "show fix/bug")
        self.say(CANNOT_TELL, "line 2 of fix__bug.jsonl", "done fix/bug question --by x")

    def test_two_at_once_cannot_take_the_same_station(self):
        self.through("shape")
        (self.bin / "gh.json").write_text("{}")
        workers = [
            subprocess.Popen(
                [
                    JIGS / self.jig,
                    "take",
                    "fix/bug",
                    "question",
                    "--by",
                    f"worker {number}",
                ],
                env=self.env,
                stdout=subprocess.DEVNULL,
            )
            for number in range(8)
        ]
        self.assertEqual(sorted(each.wait(30) for each in workers), [YES] + [NO] * 7)


class HelpTest(JigTest):
    def test_help_does_no_work(self):
        self.env["IMCP_FLOOR_HOME"] = "/nowhere"
        for self.jig in ("proven-in-the-real-app", "as-fast-as-before", "fit-to-send"):
            with self.subTest(jig=self.jig):
                first, rest = self.expect(YES, "", "--help")
                self.assertIn("Read-only:", first + rest)
        self.jig = "record-same-app"
        self.expect(YES, "usage:", "--help", private="Writes one proof record")
        self.jig = "station"
        self.expect(YES, "usage:", "--help", private="list and show only read")


if __name__ == "__main__":
    unittest.main()
