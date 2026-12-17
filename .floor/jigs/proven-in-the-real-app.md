---
jig: proven-in-the-real-app
question: Was everything promised as proof seen in the running app, at this version?
run: proven-in-the-real-app
mode: reports
because: tests can pass on a change that nobody has tried in the running app
approved: 2026-12-17
---

# Proven in the real app

Tests show that nothing old broke. This asks for what a user would see or experience.

- **yes**: every item under `## Proof` in the pull request was shown, with files to show for
  it, by someone who did not build the change, and at least one next to the version before.
- **no**: there is no promise, no evidence for this commit or nothing from before; something did
  not hold; or a builder proved it. A new commit needs new evidence, unless it gives the same app.
- **cannot tell**: the app was not tied to its commit when it ran, the record has a mistake in it,
  there is more than a list under `## Proof`, or this machine has no private folder.

Not noticed: whether the evidence shows what the record says, whether the app was really built
from the commit named, a program that the change touches and the record leaves out, and a promise
that should have been made and was not.

## The record

Evidence stays on the machine where it was made, in
`~/.local/state/imcp-floor/proof/<full commit>/`. Beside the logs and pictures is `proof.json`:

    {
      "builders": ["everyone who wrote a part of the change"],
      "prover": "who ran the app",
      "builds": {
        "before": {
          "commit": "<the full commit on the original main where the change starts>",
          "sha256": {"Contents/MacOS/iMCP.debug.dylib": "<64 hex characters>"},
          "hashed_before_run": true
        },
        "after": {
          "commit": "<the full commit of the change>",
          "sha256": {"Contents/MacOS/iMCP.debug.dylib": "<64 hex characters>"},
          "hashed_before_run": true
        }
      },
      "cases": [
        {
          "case": "the same words as in the pull request",
          "held": true,
          "before": ["before.log"],
          "after": ["after.log"]
        }
      ],
      "calls": {
        "events_fetch": {
          "before": {"count": 300, "median_ms": 12.2},
          "after": {"count": 300, "median_ms": 12.2}
        }
      }
    }

- `sha256` names each program in the app that the change touches, with the same ones on both
  sides. A Debug build of iMCP has its own code in `iMCP.debug.dylib`, a Release build in `iMCP`.
  A change to the command line tool needs `Contents/MacOS/imcp-server`, and one to the helper or
  the signature service needs the program of that.
- `hashed_before_run` is true only if the hash was written down before the app was started.
- `before` may be left out of a case where the old version has nothing to show.
- `calls` is for [as-fast-as-before](as-fast-as-before.md). Use the name of the tool.

## After a change to comments

A commit that only changes comments or the README gives the same app, so the older proof still
holds. `record-same-app` builds the release version of both commits and compares everything in them:

    .floor/jigs/record-same-app --dir <clone> <tested commit> <new commit>

If all are the same, it writes a record for the new commit that points to the older one, and the
answer names both. Test builds will not do, because they contain line numbers. Compiled images
are compared by what is in them, because Xcode packs the same images in different ways.
