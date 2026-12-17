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

1. **Start from the original.** Branch off `upstream/main`, never off `floor`. Write down the
   goal, and what will be shown in the running app, before building.
2. **Build, prove, review.** Three different workers. The proof comes from the running app,
   built from a clean checkout of the commit, next to the app as it was before.
3. **Look before the push.** A push to this fork is public at once. From a checkout of this
   branch: `.floor/jigs/fit-to-send --before-push --base upstream/main --head <branch>`.
4. **Bring this branch up to date.** Merge `upstream/main` into `floor` and push it to the fork.
   Otherwise the build and tests run against an older iMCP.
5. **Open a practice pull request** in this fork, always naming the fork, because `gh` would
   otherwise pick the original project:
   `gh pr create --repo lordlycastle/iMCP --base floor --head <branch> --draft --title <title>
   --body-file <file>`, with "Practice run" in the title. Its text has a `## Proof` list with one item for each thing that was to be
   shown. Never link the original project's issues or pull requests, there or in a commit: GitHub
   would show the mention in the original.
6. **Run the gate** `ready-to-merge`. It means ready to send: the practice pull request is
   closed, never merged.
7. **The owner opens the real pull request**, with a text of its own.
8. **Finished** is when the change was seen working in the owner's installed iMCP, after the
   maintainer released it. If the maintainer declines, it ends there.

The steps that the shared line calls merge and live are the maintainer's, so no check here
covers them.
