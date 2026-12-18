---
line: change
extends: change
takes: a change meant for the original iMCP project
gates:
  ready-to-merge:
    - + fit-to-send
    - + green-on-current-main
    - + proven-in-the-real-app
    - + as-fast-as-before
---

# A change for the original project

The maintainer of `mattt/iMCP` merges and releases. This line ends a change's work on our
side and starts again when a release has it. [README.md](../README.md) says what this branch
is for.

## Where a change is, and what comes next

`.floor/jigs/station` keeps a private record for each change, named after its branch. Ask it
before you start, and tell it when you finish:

    station show <branch>
    station take <branch> <station> --by "<who you are>"
    station done <branch> <station> --by "<who you are>" --commit <sha> --note "<what came of it>"

The first line of every answer names the next station. Its worker reads the step below, does it,
and records it. If it is not yours to do, such as a station of the maintainer, stop there and say
so. A station can only be skipped when the owner decided that; the note says why.

| Station | Steps |
|---|---|
| shape | 1 |
| question | 2 |
| build, prove, review | 3 |
| send | 4 to 8 |
| merge | 9: the maintainer's; `back <branch> question` when they ask for changes |
| live, watch | 10 |

It records what it is told. It does not check that a station was really done.

## The steps

1. **Start from the original.** Branch off `upstream/main`, never off `floor`. Write down the
   goal, and what will be shown in the running app, before building.
2. **Ask how else it could go wrong.** Someone who will not build the change reads the goal and
   the code it touches, and lists other ways the change could reach people, leak or slow down.
   Each answer becomes one more thing to show in the running app, or is written down as left
   out, with the reason. On trial here since 17 December 2026: the maintainer's first two reviews
   found 9 such cases that nobody had planned to show.
3. **Build, prove, review.** Three different workers.
   - The proof comes from the running app, built from a clean checkout of the commit, next to the
     app as it was before. It includes extreme inputs: a huge one, a hostile one, and a call
     cancelled halfway, on the paths with and without a question to the person.
   - The reviewer gets the change, its text and the issue, and is not told what the plan left out
     of scope. A risk that the plan accepted is still reported.
4. **Look before the push.** A push to this fork is public at once. From a checkout of this
   branch: `.floor/jigs/fit-to-send --before-push --base upstream/main --head <branch>`.
5. **Bring this branch up to date.** Merge `upstream/main` into `floor` and push it to the fork.
   Otherwise the build and tests run against an older iMCP.
6. **Open a practice pull request** in this fork, always naming the fork, because `gh` would
   otherwise pick the original project:
   `gh pr create --repo lordlycastle/iMCP --base floor --head <branch> --draft --title <title>
   --body-file <file>`, with "Practice run" in the title. Its text has a `## Proof` list with
   one item for each thing that was to be shown. Never link the original project's issues or pull
   requests, there or in a commit: GitHub would show the mention in the original.
7. **Run the gate** `ready-to-merge`. It means ready to send: the practice pull request is
   closed, never merged.
8. **The owner opens the real pull request**, with a text of its own.
9. **After the maintainer's review**, the changes asked for go through 2 to 7 again. The new
   proof is compared with the app where the change starts, not with the version that was
   reviewed. A commit that only changes comments or the README needs no new run:
   `.floor/jigs/record-same-app` shows that it gives the same app.
10. **Finished** is when the change was seen working in the owner's installed iMCP, after the
    maintainer released it. If the maintainer declines, it ends there.

The steps that the shared line calls merge and live are the maintainer's, so no check here
covers them.
